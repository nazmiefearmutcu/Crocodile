"""``cboe_bzx`` and ``cboe_europe``: Cboe's own top of book, read from captured symbol files.

The US fixture is the BZX file captured on 2026-11-28 (a Saturday: the book is closed and every
quote is zero). The Europe fixture is the CXE file the ``cboe_europe_cxe`` board captured on
2026-11-12 during the London session, with live quotes and sizes.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from crocodile.core.schema.records import BookSnapshot, Quote
from crocodile.equity.universal.http import Fetcher, HttpRequest, HttpResponse
from crocodile.equity.universal.live.base import LivePayloadError
from crocodile.equity.universal.live.model import LiveListing, LiveTier, snapshot_records
from crocodile.equity.universal.live.registry import sources_for
from crocodile.equity.universal.live.sources import cboe_books

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "live"
US_FILE = FIXTURES / "cboe_books" / "bzx_symbol_data_2026-11-28.csv"
EUROPE_FILE = FIXTURES / "sites" / "cboe_europe_cxe" / "cdnapi_cxe_symbol_data.csv"
CAPTURED_NS = 1_795_900_000_000_000_000

pytestmark = pytest.mark.usefixtures("network_forbidden")


def _fetcher(bodies: dict[str, bytes], requested: list[HttpRequest]) -> Fetcher:
    async def fetch(request: HttpRequest) -> HttpResponse:
        requested.append(request)
        body = bodies.get(
            request.url, b"Name,Volume,Ask Size,Ask Price,Bid Size,Bid Price,Last Price\n"
        )
        return HttpResponse(
            status=200, headers={"content-type": "binary/octet-stream"}, body=body, url=request.url
        )

    return fetch


def _europe_bodies() -> dict[str, bytes]:
    cxe, bxe = cboe_books.EUROPE_URLS
    header = (
        b"Name,Company Name / Description,EUR Notional,Volume,Ask Size,Ask Price,"
        b"Bid Size,Bid Price,Last Price,Close Price\n"
    )
    return {
        cxe: EUROPE_FILE.read_bytes(),
        bxe: header + b"SHELLa,Shell PLC,1,1245,0,0E-8,0,0E-8,43.635,43.635\n",
    }


async def test_a_closed_us_book_gives_the_last_price_and_no_quote() -> None:
    requested: list[HttpRequest] = []
    source = cboe_books.CboeUsLive(
        fetch=_fetcher({cboe_books.US_URL: US_FILE.read_bytes()}, requested)
    )
    listings = [
        LiveListing("XNAS", "AAPL"),
        LiveListing("XNYS", "BRK.B"),
        LiveListing("XNAS", "NOPE"),
    ]
    snapshots = {
        s.listing.local_symbol: s for s in await source.snapshots(listings, captured_ns=CAPTURED_NS)
    }
    assert len(requested) == 1 and requested[0].url == cboe_books.US_URL
    assert set(snapshots) == {"AAPL", "BRK.B"}
    aapl = snapshots["AAPL"]
    assert aapl.source == "cboe_bzx" and aapl.symbol_raw == "AAPL"
    assert aapl.last == 359.38 and aapl.volume == 856843.0
    assert aapl.bids == () and aapl.asks == ()
    assert aapl.tier is LiveTier.LAST
    assert (aapl.currency, aapl.price_scale) == ("USD", 0)
    assert snapshot_records(aapl) == []


async def test_the_file_is_read_once_for_many_listings_and_polls() -> None:
    requested: list[HttpRequest] = []
    source = cboe_books.CboeUsLive(
        fetch=_fetcher({cboe_books.US_URL: US_FILE.read_bytes()}, requested)
    )
    await source.snapshots([LiveListing("XNAS", "AAPL")], captured_ns=CAPTURED_NS)
    await source.snapshots([LiveListing("XNAS", "NVDA")], captured_ns=CAPTURED_NS + 5 * 10**9)
    assert len(requested) == 1
    await source.snapshots([LiveListing("XNAS", "NVDA")], captured_ns=CAPTURED_NS + 20 * 10**9)
    assert len(requested) == 2


async def test_a_quoted_europe_book_is_a_sized_top_of_book_in_pence_for_london() -> None:
    requested: list[HttpRequest] = []
    source = cboe_books.CboeEuropeLive(fetch=_fetcher(_europe_bodies(), requested))
    snapshots = await source.snapshots([LiveListing("XLON", "RR")], captured_ns=CAPTURED_NS)
    assert [r.url for r in requested] == list(cboe_books.EUROPE_URLS)
    (rr,) = snapshots
    assert rr.source == "cboe_europe" and rr.symbol_raw == "RRl"
    assert [(level.price, level.size) for level in rr.bids] == [(1377.2, 216.0)]
    assert [(level.price, level.size) for level in rr.asks] == [(1377.8, 408.0)]
    assert rr.last == 1377.4
    assert rr.tier is LiveTier.L1
    assert (rr.currency, rr.price_scale) == ("GBP", 2)
    kinds = [type(record) for record in snapshot_records(rr)]
    assert kinds == [BookSnapshot, Quote]


async def test_europe_reads_the_second_book_for_a_symbol_the_first_lacks() -> None:
    source = cboe_books.CboeEuropeLive(fetch=_fetcher(_europe_bodies(), []))
    (shell,) = await source.snapshots([LiveListing("XAMS", "SHELL")], captured_ns=CAPTURED_NS)
    assert shell.symbol_raw == "SHELLa" and shell.last == 43.635 and shell.currency == "EUR"


def test_the_europe_spellings_drop_separators_and_a_london_class() -> None:
    assert cboe_books.europe_candidates("NOVO B", "XCSE") == ("NOVOBc",)
    assert cboe_books.europe_candidates("VOLV-B", "XSTO") == ("VOLVBs",)
    assert cboe_books.europe_candidates("BT.A", "XLON") == ("BTAl", "BTl")
    assert cboe_books.europe_candidates("MC", "XPAR") == ("MCp",)
    assert cboe_books.europe_candidates("AAPL", "XNAS") == ()


async def test_a_file_without_the_quote_columns_is_refused() -> None:
    bodies = {cboe_books.US_URL: b"Name,Price\nAAPL,1\n"}
    source = cboe_books.CboeUsLive(fetch=_fetcher(bodies, []))
    with pytest.raises(LivePayloadError):
        await source.snapshots([LiveListing("XNAS", "AAPL")], captured_ns=CAPTURED_NS)


async def test_another_market_is_not_asked() -> None:
    requested: list[HttpRequest] = []
    source = cboe_books.CboeUsLive(fetch=_fetcher({}, requested))
    assert await source.snapshots([LiveListing("XLON", "VOD")], captured_ns=CAPTURED_NS) == []
    assert requested == []


def test_the_chains_ask_cboe_before_the_last_price_floor_and_after_the_home_exchange() -> None:
    assert [cls.name for cls in sources_for("XNAS")][:2] == ["cboe_bzx", "tradingview"]
    assert next(cls.name for cls in sources_for("XLON")) == "cboe_europe"
    # The exchange's own top of book stays first where it has one.
    assert [cls.name for cls in sources_for("XSWX")][:2] == ["six", "cboe_europe"]
    assert [cls.name for cls in sources_for("XETR")][:2] == ["boerse_frankfurt", "cboe_europe"]
    assert not cboe_books.CboeUsLive.official and not cboe_books.CboeEuropeLive.official
