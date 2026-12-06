"""Blend several holdings' growth rates into one, weighted by value."""

from equicast.allocation import weighted_rates


def test_blends_by_value() -> None:
    values = {"A": 300.0, "B": 100.0}
    rates = {"A": {1: 0.10, 5: 0.20}, "B": {1: 0.20, 5: 0.40}}
    result = weighted_rates(values, rates)
    assert result[1] == (300 * 0.10 + 100 * 0.20) / 400
    assert result[5] == (300 * 0.20 + 100 * 0.40) / 400


def test_period_needs_enough_value_with_history() -> None:
    values = {"A": 100.0, "B": 300.0}
    rates = {"A": {1: 0.10, 10: 0.5}, "B": {1: 0.20, 10: None}}
    assert weighted_rates(values, rates)[10] is None
    assert weighted_rates(values, rates, minimum=0.2)[10] == 0.5


def test_ignores_worthless_and_unrated_holdings() -> None:
    values = {"A": 100.0, "B": 0.0, "C": 100.0}
    rates = {"A": {1: 0.10}, "B": {1: 0.90}}
    assert weighted_rates(values, rates)[1] == 0.10
    assert weighted_rates({}, {}) == {}
