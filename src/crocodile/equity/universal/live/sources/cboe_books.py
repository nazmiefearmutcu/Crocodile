"""Cboe's own top of book for the listings of other exchanges: US and European shares.

Cboe runs lit order books that trade the shares listed on other exchanges, and it publishes, for
each book, one CSV of every symbol that book traded or quoted that day: its best bid and ask
with their sizes, its last trade and its volume. One plain request answers for every listing of
a market, so a whole watch list costs one download.

- US: the BZX book, ``cdn-api.cboe.com/api/us/equities/market-statistics/symbol-data/bzx/
  bzx-equities-symbol-data.csv`` (about 9,700 symbols on 2026-11-27). Symbols are the plain
  tickers; a share class is written with a dot (``BRK.B``), as the listing master writes it.
- Europe: the CXE and BXE books, ``.../europe/equities/market-statistics/symbol-data/{cxe,bxe}/
  ...-equities-symbol-data.csv`` (about 2,600 symbols together). Symbols are Cboe's uniform
  symbology: the issuer code with every separator removed and one lower-case letter for the
  home market (``VODl`` London, ``MCp`` Paris, ``NOVOBc`` Copenhagen, ``VOLVBs`` Stockholm).

Ruling: the book is Cboe's, never the listing exchange's, and the record says so: the source
name is ``cboe_bzx`` or ``cboe_europe``, ``official`` is false, and the volume and last price
are Cboe's own prints on that book, a fraction of the market's consolidated trading. Cost if
wrong: a reader would take a venue's book for the listing exchange's.

Ruling: a closed book publishes zero prices and sizes. A zero price is no level (``clean_levels``
drops it), so outside the session the snapshot is a last price only (tier ``LAST``) and inside
it a top of book with sizes (tier ``L1``).

Ruling: London prices are in pence (``VODl`` 103.90 on a 103.90p share), so London snapshots
carry ``GBP`` with ``price_scale`` 2, as the exchange table's quote scale says; every other
market's prices are in its major unit.

Ruling: the file is downloaded at most once per ``_CACHE_S`` seconds (the CDN itself caches it
for 30 s), however many listings are polled.

The module is ASCII-only, as every new file in ``equity/universal`` must be.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Mapping, Sequence
from typing import ClassVar, Final

from crocodile.core.markets.exchanges import ExchangeRegistry
from crocodile.core.markets.usage import UsageClass
from crocodile.equity.universal.live.base import LivePayloadError, LiveSource, to_float
from crocodile.equity.universal.live.model import (
    LiveListing,
    LiveSnapshot,
    LiveTier,
    clean_levels,
)

__all__ = [
    "EUROPE_LETTERS",
    "EUROPE_URLS",
    "US_URL",
    "CboeEuropeLive",
    "CboeUsLive",
    "europe_candidates",
    "parse_symbol_data",
]

US_URL: Final = (
    "https://cdn-api.cboe.com/api/us/equities/market-statistics/symbol-data/bzx/"
    "bzx-equities-symbol-data.csv"
)
EUROPE_URLS: Final[tuple[str, ...]] = (
    "https://cdn-api.cboe.com/api/europe/equities/market-statistics/symbol-data/cxe/"
    "cxe-equities-symbol-data.csv",
    "https://cdn-api.cboe.com/api/europe/equities/market-statistics/symbol-data/bxe/"
    "bxe-equities-symbol-data.csv",
)
EUROPE_LETTERS: Final[Mapping[str, str]] = {
    "XLON": "l",
    "XPAR": "p",
    "XAMS": "a",
    "XBRU": "b",
    "XLIS": "u",
    "XETR": "d",
    "XSWX": "z",
    "XMIL": "m",
    "BMEX": "e",
    "XSTO": "s",
    "XCSE": "c",
    "XHEL": "h",
    "XOSL": "o",
    "XDUB": "i",
    "XWBO": "v",
}
"""Home market of a Cboe Europe symbol, by its last letter (read off the files on 2026-11-29)."""

_US_MICS: Final = frozenset({"XNAS", "XNYS"})
_CACHE_S: Final = 15.0
_NS: Final = 1_000_000_000
_REQUIRED: Final = (
    "Name",
    "Volume",
    "Ask Size",
    "Ask Price",
    "Bid Size",
    "Bid Price",
    "Last Price",
)

Row = Mapping[str, str]


def parse_symbol_data(source: str, body: bytes) -> dict[str, Row]:
    """The rows of one Cboe symbol-data CSV, keyed by symbol."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise LivePayloadError(source, f"body is not UTF-8: {exc}") from exc
    reader = csv.DictReader(io.StringIO(text))
    header = tuple(reader.fieldnames or ())
    missing = [column for column in _REQUIRED if column not in header]
    if missing:
        raise LivePayloadError(source, f"symbol data lacks columns {missing}")
    rows: dict[str, Row] = {}
    for row in reader:
        name = (row.get("Name") or "").strip()
        if name and name not in rows:
            rows[name] = row
    if not rows:
        raise LivePayloadError(source, "symbol data has no rows")
    return rows


def europe_candidates(local_symbol: str, mic: str) -> tuple[str, ...]:
    """The Cboe Europe spellings a listing may have, most likely first."""
    letter = EUROPE_LETTERS.get(mic)
    if letter is None:
        return ()
    compact = "".join(char for char in local_symbol if char.isalnum())
    out = [compact + letter]
    head = local_symbol.split(".", 1)[0]
    if head and head != local_symbol and head.isalnum():
        # London writes a share class after a dot (BT.A); Cboe drops it (BTl).
        out.append(head + letter)
    return tuple(dict.fromkeys(out))


def _positive(value: str | None) -> float | None:
    number = to_float(value)
    return number if number is not None and number > 0.0 else None


class _CboeBooks(LiveSource):
    """The shared reader: download the market's files, then answer every listing from them."""

    usage_class: ClassVar[UsageClass] = UsageClass.DISPLAY
    official: ClassVar[bool] = False
    max_tier: ClassVar[LiveTier] = LiveTier.L1
    depth_levels: ClassVar[int] = 1
    batch_size: ClassVar[int] = 500
    min_interval_s: ClassVar[float] = 5.0
    urls: ClassVar[tuple[str, ...]]

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[arg-type]
        self._rows: dict[str, Row] = {}
        self._read_ns: int | None = None

    async def _board(self, captured_ns: int) -> dict[str, Row]:
        if self._read_ns is not None and 0 <= captured_ns - self._read_ns < _CACHE_S * _NS:
            return self._rows
        merged: dict[str, Row] = {}
        for url in self.urls:
            response = await self._get(url)
            for name, row in parse_symbol_data(self.name, response.body).items():
                merged.setdefault(name, row)
        self._rows, self._read_ns = merged, captured_ns
        return merged

    def _spellings(self, listing: LiveListing) -> tuple[str, ...]:
        raise NotImplementedError

    def _scale(self, mic: str) -> int:
        return ExchangeRegistry().get(mic).quote_scale

    async def snapshots(
        self, listings: Sequence[LiveListing], *, captured_ns: int
    ) -> list[LiveSnapshot]:
        wanted = [listing for listing in listings if self.serves(listing)]
        if not wanted:
            return []
        rows = await self._board(captured_ns)
        out: list[LiveSnapshot] = []
        for listing in wanted:
            row = next((rows[s] for s in self._spellings(listing) if s in rows), None)
            if row is None:
                continue
            snapshot = LiveSnapshot(
                source=self.name,
                listing=listing,
                symbol_raw=row["Name"],
                captured_ns=captured_ns,
                last=_positive(row.get("Last Price")),
                volume=to_float(row.get("Volume")),
                bids=clean_levels(
                    [(_positive(row.get("Bid Price")), to_float(row.get("Bid Size")))],
                    descending=True,
                ),
                asks=clean_levels(
                    [(_positive(row.get("Ask Price")), to_float(row.get("Ask Size")))],
                    descending=False,
                ),
                currency=ExchangeRegistry().get(listing.mic).currency,
                price_scale=self._scale(listing.mic),
            )
            if not snapshot.is_empty:
                out.append(snapshot)
        return out


class CboeUsLive(_CboeBooks):
    """Cboe BZX's top of book and its own prints, for NYSE- and Nasdaq-listed shares."""

    name: ClassVar[str] = "cboe_bzx"
    attribution: ClassVar[str | None] = "Source: Cboe BZX U.S. Equities (cboe.com); Cboe's own book"
    supported_mics: ClassVar[frozenset[str]] = _US_MICS
    urls: ClassVar[tuple[str, ...]] = (US_URL,)

    def _spellings(self, listing: LiveListing) -> tuple[str, ...]:
        return (listing.local_symbol.upper(),)


class CboeEuropeLive(_CboeBooks):
    """Cboe Europe's CXE and BXE tops of book, for the shares of fifteen home markets."""

    name: ClassVar[str] = "cboe_europe"
    attribution: ClassVar[str | None] = "Source: Cboe Europe Equities (cboe.com); Cboe's own book"
    supported_mics: ClassVar[frozenset[str]] = frozenset(EUROPE_LETTERS)
    urls: ClassVar[tuple[str, ...]] = EUROPE_URLS

    def _spellings(self, listing: LiveListing) -> tuple[str, ...]:
        return europe_candidates(listing.local_symbol, listing.mic)
