"""Tick-rule sides, minute-bar prints and a session's range profile: pure functions, no I/O.

A market that publishes no tape and no book still publishes one-minute bars and the session's
figures. Three things a terminal needs can be derived from those, the same three a crypto venue
gives directly: prints for a time-and-sales table, an aggressor side for delta and order flow,
and a volume-at-price picture for a heatmap. This module holds the arithmetic and nothing else,
so a consumer can use it without loading any data source.
:mod:`crocodile.equity.universal.live.tape` builds the live layer's prints and canonical records
from it, under the provenance bases ``minute_bar_print`` (DERIVED) and
``session_range_profile`` (SYNTHETIC).

Ruling: the tick rule never invents a side for the first print it sees. Without a previous price
(the previous session's close, or an earlier print) there is no tick to read, so the first print
is ``unknown``. Cost if wrong: every session would open on a fabricated buy or sell of its first
minute's whole volume.

Ruling: a zero tick repeats the previous side (the zero-plus/zero-minus convention of Lee and
Ready), and a zero tick with no previous side is ``unknown``.

Ruling: a bar without volume is no print. A minute that did not trade has nothing to report.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final, NamedTuple, Protocol

from crocodile.core.schema.enums import Side

__all__ = [
    "MAX_PROFILE_BUCKETS",
    "BarLike",
    "BarPrint",
    "TickRule",
    "bar_prints",
    "session_range_profile",
    "tick_side",
]

MAX_PROFILE_BUCKETS: Final = 400
"""A session range profile never has more buckets than this; a finer tick is coarsened."""

_PROFILE_FLOOR: Final = 0.15
"""Weight of the session's high and low relative to its typical price (the triangle's base)."""


class BarLike(Protocol):
    """The fields a bar needs to become a print."""

    @property
    def ts_ns(self) -> int: ...

    @property
    def close(self) -> float: ...

    @property
    def volume(self) -> float: ...


class BarPrint(NamedTuple):
    """One minute of trading as one print: the bar's volume at its close, at the bar's start."""

    ts_ns: int
    price: float
    size: float
    side: Side


def _finite_positive(value: float | None) -> bool:
    return value is not None and math.isfinite(value) and value > 0.0


def tick_side(price: float, previous_price: float | None, previous_side: Side) -> Side:
    """The tick rule for one print: uptick buy, downtick sell, zero tick repeats the side."""
    if previous_price is None or not _finite_positive(previous_price):
        return Side.UNKNOWN
    if price > previous_price:
        return Side.BUY
    if price < previous_price:
        return Side.SELL
    return previous_side


@dataclass(slots=True)
class TickRule:
    """A streaming tick-rule classifier: feed it prices in time order, read back sides.

    ``seed`` is the price before the first print (the previous session's close, or the last
    price already shown); without one the first print is ``unknown``.
    """

    seed: float | None = None
    _price: float | None = field(default=None, init=False)
    _side: Side = field(default=Side.UNKNOWN, init=False)

    def __post_init__(self) -> None:
        if self.seed is not None and _finite_positive(self.seed):
            self._price = float(self.seed)

    @property
    def last_side(self) -> Side:
        return self._side

    def classify(self, price: float) -> Side:
        """The side of a print at ``price``; non-finite or non-positive prices are unknown."""
        if not _finite_positive(price):
            return Side.UNKNOWN
        side = tick_side(price, self._price, self._side)
        self._price = float(price)
        self._side = side
        return side


def bar_prints(
    bars: Sequence[BarLike], *, prev_close: float | None = None, limit: int | None = None
) -> list[BarPrint]:
    """One print per bar that traded, oldest first, its side by the tick rule on closes.

    ``prev_close`` seeds the tick rule (the previous session's close); ``limit`` keeps only the
    newest prints, after the sides were inferred over the whole sequence, so a truncated tape
    reads the same sides a full one does. Bars out of time order are sorted; a bar with a
    non-finite or non-positive close is skipped and does not move the tick, and a bar without
    volume moves the tick but is no print.
    """
    rule = TickRule(seed=prev_close)
    out: list[BarPrint] = []
    for bar in sorted(bars, key=lambda item: int(item.ts_ns)):
        close, volume = float(bar.close), float(bar.volume)
        if not _finite_positive(close):
            continue
        side = rule.classify(close)
        if _finite_positive(volume):
            out.append(BarPrint(int(bar.ts_ns), close, volume, side))
    if limit is not None and limit >= 0 and len(out) > limit:
        out = out[len(out) - limit :] if limit else []
    return out


def _bucket_tick(low: float, high: float, tick: float) -> float:
    span = high - low
    if span <= 0.0 or not tick > 0.0:
        return tick
    buckets = span / tick
    if buckets <= MAX_PROFILE_BUCKETS:
        return tick
    return tick * math.ceil(buckets / MAX_PROFILE_BUCKETS)


def session_range_profile(
    *,
    high: float,
    low: float,
    close: float,
    volume: float,
    tick: float,
) -> list[tuple[float, float]]:
    """A session's volume spread over its range, ``[(price, volume), ...]`` ascending.

    The weight of each bucket falls linearly from the typical price ``(H + L + C) / 3`` to
    ``_PROFILE_FLOOR`` of the peak at the high and the low, and the weights are scaled so the
    buckets sum to ``volume`` exactly. ``tick`` is the bucket width, coarsened so the profile
    never has more than :data:`MAX_PROFILE_BUCKETS` buckets. A session that traded at one
    price (``high == low``) is one bucket. Empty when any input is not finite and positive or
    the range is inverted.
    """
    if not all(_finite_positive(value) for value in (high, low, close, volume, tick)):
        return []
    if high < low:
        return []
    step = _bucket_tick(low, high, tick)
    first = math.floor(low / step + 1e-9)
    last = math.ceil(high / step - 1e-9)
    if last <= first:
        return [(round(first * step, 10), float(volume))]
    typical = min(max((high + low + close) / 3.0, low), high)
    reach = max(typical - low, high - typical)
    weights: list[float] = []
    prices: list[float] = []
    for index in range(first, last + 1):
        price = index * step
        distance = abs(price - typical) / reach if reach > 0.0 else 0.0
        weights.append(max(_PROFILE_FLOOR, 1.0 - (1.0 - _PROFILE_FLOOR) * min(distance, 1.0)))
        prices.append(round(price, 10))
    total = sum(weights)
    return [(price, volume * weight / total) for price, weight in zip(prices, weights, strict=True)]
