"""The session's tape and depth profile where no publisher states them, as live-layer records.

Most markets publish no tape and no book that a plain request can read: the chart's one-minute
bars and the session's figures (open, high, low, last, cumulative volume) are all there is. The
arithmetic that turns those into prints with a side and into a range profile lives in
:mod:`crocodile.core.tape`, free of any data source; this module gives it the live layer's
shapes and provenance.

- :func:`bar_prints` turns minute bars into :class:`LivePrint` values: one per minute that
  traded, the bar's whole volume at its close, stamped with the bar's start, its side inferred
  by the tick rule on consecutive closes. Basis ``minute_bar_print`` (DERIVED).
- :class:`TickRule` and :func:`tick_side` are the same inference for a stream.
- :func:`session_range_profile` spreads a session's volume over its own range when nothing
  finer than the session's figures is known. Basis ``session_range_profile`` (SYNTHETIC).
- :func:`bar_print_records` turns derived prints into canonical ``Trade`` records.

The module is ASCII-only, as every new file in ``equity/universal`` must be.
"""

from __future__ import annotations

from collections.abc import Sequence

from crocodile.core.schema.enums import AssetClass
from crocodile.core.schema.provenance import provenance_fields
from crocodile.core.schema.records import Trade
from crocodile.core.tape import (
    MAX_PROFILE_BUCKETS,
    BarLike,
    TickRule,
    session_range_profile,
    tick_side,
)
from crocodile.core.tape import bar_prints as _core_bar_prints
from crocodile.equity.universal.live.bases import (
    BASIS_MINUTE_BAR_PRINT,
    BASIS_SESSION_RANGE_PROFILE,
)
from crocodile.equity.universal.live.model import LiveListing, LivePrint

__all__ = [
    "BASIS_MINUTE_BAR_PRINT",
    "BASIS_SESSION_RANGE_PROFILE",
    "MAX_PROFILE_BUCKETS",
    "BarLike",
    "TickRule",
    "bar_print_records",
    "bar_prints",
    "session_profile_confidence",
    "session_range_profile",
    "tick_side",
]


def bar_prints(
    bars: Sequence[BarLike], *, prev_close: float | None = None, limit: int | None = None
) -> list[LivePrint]:
    """One derived :class:`LivePrint` per bar that traded, oldest first (see the core module).

    Each print's ``id`` is ``bar-<start ns>``, so a print derived twice from the same bar is
    recognisably the same print.
    """
    return [
        LivePrint(
            price=item.price,
            size=item.size,
            ts_ns=item.ts_ns,
            side=item.side,
            id=f"bar-{item.ts_ns}",
        )
        for item in _core_bar_prints(bars, prev_close=prev_close, limit=limit)
    ]


def bar_print_records(
    listing: LiveListing,
    prints: Sequence[LivePrint],
    *,
    source: str,
    captured_ns: int,
    interval_s: float = 60.0,
    asset_class: AssetClass = AssetClass.EQUITY,
    currency: str | None = None,
    price_scale: int | None = None,
) -> list[Trade]:
    """Derived prints as canonical ``Trade`` records, basis ``minute_bar_print``.

    ``source`` is the chart source the bars came from (the record keeps its real source name);
    ``interval_s`` is the bar width the prints stand for and scores the confidence.
    """
    tail = provenance_fields("minute_bar_print", {"interval_s": float(interval_s)})
    records: list[Trade] = []
    for item in prints:
        stamp = item.ts_ns
        records.append(
            Trade(
                source=source,
                symbol=listing.symbol,
                symbol_raw=listing.local_symbol,
                local_ts=captured_ns,
                asset_class=asset_class,
                source_ts=stamp,
                prov=tail.prov,
                prov_basis=tail.prov_basis,
                prov_confidence=tail.prov_confidence,
                prov_inputs=tail.prov_inputs,
                id=item.id if item.id is not None else f"bar-{stamp}",
                price=item.price,
                amount=item.size,
                side=item.side,
                currency=currency,
                price_scale=price_scale,
            )
        )
    return records


def session_profile_confidence(bars: int) -> float:
    """The registered confidence of a ``session_range_profile`` built from ``bars`` bars."""
    return provenance_fields("session_range_profile", {"bars": float(bars)}).prov_confidence
