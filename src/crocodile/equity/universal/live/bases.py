"""Provenance bases of the live layer.

Three ways a live record comes to exist, each registered once here so that
:func:`crocodile.core.schema.provenance.provenance_fields` is the only place a live record gets
its tail from. :mod:`crocodile.equity.universal.live.model` imports this module, so the bases are
registered before any snapshot is turned into records.

The module is ASCII-only, as every new file in ``equity/universal`` must be.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from crocodile.core.schema.provenance import (
    ConfidenceInputError,
    Provenance,
    register_basis,
)

__all__ = [
    "BASIS_MINUTE_BAR_PRINT",
    "BASIS_POLLED_BOOK",
    "BASIS_POLLED_PRINT",
    "BASIS_SESSION_RANGE_PROFILE",
    "BASIS_VOLUME_DELTA",
]

BASIS_POLLED_BOOK = "polled_book_snapshot"
BASIS_POLLED_PRINT = "polled_last_print"
BASIS_VOLUME_DELTA = "volume_delta_print"
BASIS_MINUTE_BAR_PRINT = "minute_bar_print"
BASIS_SESSION_RANGE_PROFILE = "session_range_profile"


@register_basis(BASIS_POLLED_BOOK, level=Provenance.NATIVE, inputs=[])
def _polled_book_snapshot(_: Mapping[str, Any]) -> float:
    """A publisher's resting ladder, read by polling: 1.0, by definition.

    Every price and size in the record is the publisher's own statement of the book at the
    instant it stamped, copied and not reconstructed, which is native's argument. Nothing is
    modelled and nothing is interpolated, so there is no measurement that varies between two
    polls of the same method and the formula is a constant.

    What polling costs is completeness between records, not the truth of a record: orders that
    rest and cancel between two polls are never seen, and the ladder is only as deep as the
    publisher exposes (``depth`` on the record says how many levels that was). The basis exists
    for its name, as ``listing_directory`` does: ``WHERE prov_basis = 'polled_book_snapshot'``
    separates these sampled ladders from a venue's continuous incremental feed, which ``native``
    alone could not. A delayed publisher is still native; its delay is carried on the live
    snapshot and in ``source_ts``, never hidden.
    """
    return 1.0


@register_basis(BASIS_POLLED_PRINT, level=Provenance.NATIVE, inputs=[])
def _polled_last_print(_: Mapping[str, Any]) -> float:
    """A print the publisher itself reported, read by polling: 1.0, by definition.

    The record is one real trade: the publisher stated its price and its size, either as a row
    of its own tape or as the "last trade" beside its quote. Both numbers are copied, so the
    record is fully sampled at its own level and the formula is a constant.

    This is not ``scraped_last_price``, which scores 0.0 because that page publishes no size and
    the record's quantity is therefore invented. Here the size is published, and a snapshot whose
    publisher states no size produces no trade at all. What polling costs is the tape's
    completeness: a "last trade" poll sees one print per poll and misses the ones between, which
    is why the basis has its own name. The aggressor side is ``unknown`` unless the publisher
    states it.
    """
    return 1.0


@register_basis(BASIS_VOLUME_DELTA, level=Provenance.DERIVED, inputs=["trade"])
def _volume_delta_print(inputs: Mapping[str, Any]) -> float:
    """Trading between two polls, reported as one print: ``min(1, cadence_s / gap_s)``.

    When a publisher states a last price and a cumulative session volume but no per-print size,
    the volume traded between two consecutive polls is the difference of the two cumulative
    figures. This method reports that difference as a single print at the later poll's last
    price. The size is exact in aggregate and the price is exact for the last print of the
    interval; what is lost is how many prints there were and at which prices the earlier ones
    traded, which is why the level is DERIVED and never NATIVE.

    The score is sampling adequacy at that level: a poll that arrives at the declared cadence
    scores 1.0, and one that arrives after a gap of ``gap_s`` seconds scores the fraction of the
    interval the declared cadence would have resolved. A two-minute outage on a ten-second
    cadence scores 1/12, because that single print stands for twelve polls' worth of trading.
    """
    try:
        cadence = float(inputs["cadence_s"])
        gap = float(inputs["gap_s"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfidenceInputError(
            "volume_delta_print needs numeric 'cadence_s' and 'gap_s' inputs"
        ) from exc
    if not (math.isfinite(cadence) and math.isfinite(gap)) or not (cadence > 0.0 and gap > 0.0):
        raise ConfidenceInputError(
            f"'cadence_s' and 'gap_s' must be finite and positive, got {cadence!r} and {gap!r}"
        )
    return min(1.0, cadence / gap)


@register_basis(BASIS_MINUTE_BAR_PRINT, level=Provenance.DERIVED, inputs=["ohlcv"])
def _minute_bar_print(inputs: Mapping[str, Any]) -> float:
    """One minute of trading, reported as one print: ``min(1, 60 / interval_s)``.

    Where no publisher states a tape, the chart's one-minute bars still state what traded: the
    bar's volume is every share that changed hands in that minute, and its close is the price
    the minute ended at. This method reports each bar with volume as a single print of the
    bar's whole volume at its close, stamped with the bar's start. The aggressor side is
    inferred by the tick rule on consecutive closes (an uptick is a buy, a downtick a sell, an
    unchanged close repeats the previous side), which is why the level is DERIVED and never
    NATIVE: the price of every earlier print of the minute, their count and their sides are
    lost.

    The score is sampling adequacy at that level. A one-minute bar resolves the minute it
    describes, so it scores 1.0; a coarser bar of ``interval_s`` seconds stands for
    ``interval_s / 60`` minutes of trading in one print and scores the inverse. A whole
    session's bar (``interval_s`` = 23400 for a 6.5 hour session) scores about 0.003.
    """
    try:
        interval = float(inputs["interval_s"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfidenceInputError("minute_bar_print needs a numeric 'interval_s' input") from exc
    if not math.isfinite(interval) or not interval > 0.0:
        raise ConfidenceInputError(f"'interval_s' must be finite and positive, got {interval!r}")
    return min(1.0, 60.0 / interval)


@register_basis(BASIS_SESSION_RANGE_PROFILE, level=Provenance.SYNTHETIC, inputs=["ohlcv"])
def _session_range_profile(inputs: Mapping[str, Any]) -> float:
    """A session's volume spread over its own range: ``min(1, bars / 390)``.

    When the only statement of a session is its figures (open, high, low, last and the
    cumulative volume) there is no record of where inside the range the volume traded. This
    method spreads the volume over the range with a triangular weight that peaks at the
    session's typical price ``(H + L + C) / 3`` and falls to a floor at the high and the low,
    so that every price the session reached carries some volume and the point of control sits
    where the session's own figures centre it. The shape is a model, not an observation, which
    is why the level is SYNTHETIC.

    The score is sampling adequacy against a fully sampled session of 390 one-minute bars:
    the profile of a session known only by its figures (``bars`` = 1) scores 1/390, and one
    built from the session's full minute history would score 1.0, at which point the minute
    bars themselves are the better method.
    """
    try:
        bars = float(inputs["bars"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfidenceInputError("session_range_profile needs a numeric 'bars' input") from exc
    if not math.isfinite(bars) or not bars > 0.0:
        raise ConfidenceInputError(f"'bars' must be finite and positive, got {bars!r}")
    return min(1.0, bars / 390.0)
