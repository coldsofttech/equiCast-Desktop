"""A pie's realised profit and change since the previous close."""

from equicast.db.pie_trades import PieTrade
from equicast.pies.summary import day_change, realised_profit
from equicast.pies.value_series import Priced, Step


def test_realised_profit_uses_the_average_cost_at_the_time() -> None:
    trades = [
        PieTrade("AAPL", "2026-01-01", "BUY", 10, 100.0),
        PieTrade("AAPL", "2026-01-02", "BUY", 10, 120.0),
        PieTrade("AAPL", "2026-01-03", "SELL", 5, 130.0),
    ]
    assert realised_profit(trades) == 100.0


def test_day_change_values_todays_shares_at_the_last_two_closes() -> None:
    steps = {"AAPL": [Step("2026-01-01", 10, 1000.0)]}
    priced = {"AAPL": Priced(["2026-01-01", "2026-01-02"], [100.0, 110.0], [], [])}
    assert day_change(steps, priced) == (100.0, 1000.0)


def test_day_change_skips_a_symbol_with_one_close() -> None:
    steps = {"AAPL": [Step("2026-01-01", 10, 1000.0)]}
    priced = {"AAPL": Priced(["2026-01-02"], [110.0], [], [])}
    assert day_change(steps, priced) == (0.0, 0.0)
