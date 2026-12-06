from equicast.db.pie_trades import PieTrade
from equicast.pies.value_series import Priced, Step, build, first_trade_date, replay


def trade(symbol: str, day: str, side: str, quantity: float, cost: float) -> PieTrade:
    return PieTrade(symbol, day, side, quantity, cost)


def test_a_sell_takes_its_share_of_the_cost_away() -> None:
    steps = replay(
        [trade("A", "2026-01-01", "BUY", 10, 10), trade("A", "2026-02-01", "SELL", 4, 20)]
    )
    assert steps["A"] == [Step("2026-01-01", 10, 100), Step("2026-02-01", 6, 60)]


def test_value_follows_the_position_held_on_each_day() -> None:
    steps = replay([trade("A", "2026-01-02", "BUY", 2, 10)])
    priced = {"A": Priced(["2026-01-01", "2026-01-02", "2026-01-03"], [5, 6, 7], [], [])}
    points = build(steps, priced, "2026-01-02")
    assert [(p.key, p.value, p.invested) for p in points] == [
        ("2026-01-02", 12, 20),
        ("2026-01-03", 14, 20),
    ]


def test_value_is_converted_at_the_rate_of_the_day_and_forward_filled() -> None:
    steps = replay([trade("A", "2026-01-01", "BUY", 1, 8)])
    priced = {"A": Priced(["2026-01-01", "2026-01-03"], [10, 10], ["2026-01-01"], [0.5])}
    values = [p.value for p in build(steps, priced, "2026-01-01")]
    assert values == [5, 5]


def test_a_symbol_without_prices_still_counts_its_cost() -> None:
    steps = replay([trade("A", "2026-01-01", "BUY", 1, 8), trade("B", "2026-01-01", "BUY", 1, 4)])
    priced = {"A": Priced(["2026-01-01"], [10], [], [])}
    (point,) = build(steps, priced, "2026-01-01")
    assert (point.value, point.invested) == (10, 12)


def test_intraday_keys_use_their_day_for_the_position() -> None:
    steps = replay([trade("A", "2026-01-01", "BUY", 1, 8)])
    priced = {"A": Priced(["2026-01-01T10:00:00+00:00"], [9], [], [])}
    (point,) = build(steps, priced, "2026-01-01")
    assert (point.key, point.value) == ("2026-01-01T10:00:00+00:00", 9)


def test_the_first_trade_date_ignores_opening_balances() -> None:
    steps = {"A": [Step("0001-01-01", 1, 1), Step("2026-03-01", 2, 2)]}
    assert first_trade_date(steps, "0001-01-01") == "2026-03-01"
    assert first_trade_date({"A": [Step("0001-01-01", 1, 1)]}, "0001-01-01") is None
