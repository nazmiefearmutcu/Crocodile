"""The derived tape and session profile of the live layer (``live.tape``).

Network-free: every input is a constructed bar or print.
"""

from __future__ import annotations

import math

import pytest

from crocodile.core.schema.enums import AssetClass, Side
from crocodile.core.schema.provenance import ConfidenceInputError, Provenance, confidence_for
from crocodile.equity.universal.live.model import LiveListing, LivePrint, LiveSnapshot
from crocodile.equity.universal.live.sources.yahoo_chart import MinuteBar
from crocodile.equity.universal.live.tape import (
    MAX_PROFILE_BUCKETS,
    TickRule,
    bar_print_records,
    bar_prints,
    session_profile_confidence,
    session_range_profile,
    tick_side,
)

pytestmark = pytest.mark.usefixtures("network_forbidden")

MIN = 60 * 10**9


def _bar(minute: int, close: float, volume: float) -> MinuteBar:
    return MinuteBar(minute * MIN, close, close, close, close, volume)


def test_the_tick_rule_reads_up_down_and_repeats_on_a_zero_tick() -> None:
    assert tick_side(10.1, 10.0, Side.UNKNOWN) is Side.BUY
    assert tick_side(9.9, 10.0, Side.BUY) is Side.SELL
    assert tick_side(10.0, 10.0, Side.SELL) is Side.SELL
    assert tick_side(10.0, 10.0, Side.UNKNOWN) is Side.UNKNOWN


def test_the_first_print_without_a_previous_price_has_no_side() -> None:
    rule = TickRule()
    assert rule.classify(10.0) is Side.UNKNOWN
    assert rule.classify(10.5) is Side.BUY
    assert rule.classify(10.5) is Side.BUY
    assert rule.classify(10.4) is Side.SELL
    assert rule.last_side is Side.SELL


def test_a_seed_gives_the_first_print_its_tick() -> None:
    assert TickRule(seed=9.0).classify(10.0) is Side.BUY
    assert TickRule(seed=11.0).classify(10.0) is Side.SELL


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_an_unusable_price_is_unknown_and_does_not_move_the_rule(bad: float) -> None:
    rule = TickRule(seed=10.0)
    assert rule.classify(bad) is Side.UNKNOWN
    assert rule.classify(10.5) is Side.BUY


def test_bar_prints_keep_every_minute_that_traded_in_time_order() -> None:
    bars = [_bar(2, 10.2, 30.0), _bar(0, 10.0, 100.0), _bar(1, 10.1, 0.0), _bar(3, 10.1, 5.0)]
    prints = bar_prints(bars, prev_close=10.0)
    assert [(p.ts_ns, p.price, p.size) for p in prints] == [
        (0, 10.0, 100.0),
        (2 * MIN, 10.2, 30.0),
        (3 * MIN, 10.1, 5.0),
    ]
    # 10.0 against the 10.0 close is a zero tick with no side yet; 10.1 (no volume) still
    # moved the rule, so 10.2 is an uptick and 10.1 a downtick.
    assert [p.side for p in prints] == [Side.UNKNOWN, Side.BUY, Side.SELL]
    assert all(p.id == f"bar-{p.ts_ns}" for p in prints)


def test_a_limit_keeps_the_newest_prints_with_the_sides_of_the_whole_sequence() -> None:
    bars = [_bar(i, 10.0 + i * 0.1, 1.0) for i in range(6)]
    full = bar_prints(bars)
    tail = bar_prints(bars, limit=2)
    assert tail == full[-2:]
    assert bar_prints(bars, limit=0) == []


def test_a_session_range_profile_conserves_volume_and_peaks_at_the_typical_price() -> None:
    levels = session_range_profile(high=11.0, low=9.0, close=10.5, volume=1000.0, tick=0.01)
    assert math.isclose(sum(v for _, v in levels), 1000.0)
    assert levels[0][0] == pytest.approx(9.0) and levels[-1][0] == pytest.approx(11.0)
    peak_price = max(levels, key=lambda level: level[1])[0]
    assert peak_price == pytest.approx((11.0 + 9.0 + 10.5) / 3.0, abs=0.01)
    assert min(v for _, v in levels) > 0.0


def test_a_one_price_session_is_one_bucket() -> None:
    assert session_range_profile(high=5.0, low=5.0, close=5.0, volume=7.0, tick=0.01) == [
        (5.0, 7.0)
    ]


def test_a_wide_range_is_coarsened_to_the_bucket_cap() -> None:
    levels = session_range_profile(high=200_000.0, low=1.0, close=5.0, volume=9.0, tick=0.01)
    assert len(levels) <= MAX_PROFILE_BUCKETS + 1
    assert math.isclose(sum(v for _, v in levels), 9.0)


@pytest.mark.parametrize(
    "inputs",
    [
        {"high": 9.0, "low": 10.0, "close": 9.5, "volume": 1.0, "tick": 0.01},
        {"high": 10.0, "low": 9.0, "close": 9.5, "volume": 0.0, "tick": 0.01},
        {"high": math.nan, "low": 9.0, "close": 9.5, "volume": 1.0, "tick": 0.01},
        {"high": 10.0, "low": 9.0, "close": 9.5, "volume": 1.0, "tick": 0.0},
    ],
)
def test_an_unusable_session_has_no_profile(inputs: dict[str, float]) -> None:
    assert session_range_profile(**inputs) == []


def test_bar_print_records_are_derived_trades_with_their_basis() -> None:
    listing = LiveListing(mic="XIST", local_symbol="THYAO")
    prints = [LivePrint(price=310.0, size=1000.0, ts_ns=5 * MIN, side=Side.BUY, id="bar-x")]
    records = bar_print_records(
        listing, prints, source="yahoo_chart", captured_ns=6 * MIN, currency="TRY", price_scale=0
    )
    assert len(records) == 1
    trade = records[0]
    assert trade.source == "yahoo_chart"
    assert trade.symbol == "THYAO@XIST"
    assert trade.asset_class is AssetClass.EQUITY
    assert (trade.price, trade.amount, trade.side, trade.id) == (310.0, 1000.0, Side.BUY, "bar-x")
    assert trade.source_ts == 5 * MIN and trade.local_ts == 6 * MIN
    assert trade.prov is Provenance.DERIVED
    assert trade.prov_basis == "minute_bar_print"
    assert trade.prov_confidence == 1.0
    assert trade.prov_inputs == ["ohlcv"]


def test_the_bar_print_confidence_falls_with_the_bar_width() -> None:
    assert confidence_for("minute_bar_print", {"interval_s": 60.0}) == 1.0
    assert confidence_for("minute_bar_print", {"interval_s": 300.0}) == pytest.approx(0.2)
    with pytest.raises(ConfidenceInputError):
        confidence_for("minute_bar_print", {})
    with pytest.raises(ConfidenceInputError):
        confidence_for("minute_bar_print", {"interval_s": 0.0})


def test_the_session_profile_confidence_is_the_sampled_share_of_a_session() -> None:
    assert session_profile_confidence(1) == pytest.approx(1 / 390)
    assert session_profile_confidence(390) == 1.0
    with pytest.raises(ConfidenceInputError):
        confidence_for("session_range_profile", {"bars": -1.0})


def test_a_board_that_states_only_the_previous_close_knows_its_last_price() -> None:
    listing = LiveListing(mic="AIXK", local_symbol="KAP")
    closed = LiveSnapshot(
        source="site_aix", listing=listing, symbol_raw="KAP", captured_ns=1, prev_close=26160.0
    )
    # Still empty for a chain (no last, no book), but it says where the listing last traded.
    assert closed.is_empty
    assert closed.last is None
    assert closed.last_known == 26160.0
    nothing = LiveSnapshot(source="site_aix", listing=listing, symbol_raw="KAP", captured_ns=1)
    assert nothing.is_empty and nothing.last_known is None
