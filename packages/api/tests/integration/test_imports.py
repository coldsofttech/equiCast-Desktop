from pathlib import Path
from uuid import uuid4

import httpx2 as httpx
import pytest

FIXTURES = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "imports" / "generic"


def _csv(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def account_url(base_url: str, user_id: int) -> str:
    """The URL of a new, empty account, so every test imports into its own."""
    response = httpx.post(
        f"{base_url}/api/v1/users/{user_id}/accounts",
        json={"name": f"Import {uuid4().hex[:8]}", "account_type": "ISA"},
    )
    assert response.status_code == 201
    return f"{base_url}/api/v1/users/{user_id}/accounts/{response.json()['id']}"


def _preview(account_url: str, name: str, source: str = "auto") -> httpx.Response:
    return httpx.post(f"{account_url}/imports", json={"source": source, "content": _csv(name)})


def _commit(base_url: str, user_id: int, import_id: str, **body: object) -> httpx.Response:
    return httpx.post(
        f"{base_url}/api/v1/users/{user_id}/imports/{import_id}/commit", json=body, timeout=60
    )


def _assert_position(actual: tuple[float, float], quantity: float, average_price: float) -> None:
    assert actual[0] == quantity
    assert actual[1] == pytest.approx(average_price)


def _held(account_url: str) -> dict[str, tuple[float, float]]:
    rows = httpx.get(f"{account_url}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


def test_average_price_file_is_previewed_without_saving(account_url: str) -> None:
    response = _preview(account_url, "generic-average-price.csv")

    assert response.status_code == 200
    body = response.json()
    assert (body["source"], body["kind"]) == ("average_price", "positions")
    assert [p["ticker"] for p in body["positions"]] == ["AAPL", "MSFT", "VOD.L", "VWRL.L"]
    aapl = body["positions"][0]
    assert aapl["quantity"] == 15
    assert aapl["average_price"] == pytest.approx((10 * 150.25 + 5 * 170.00) / 15)
    assert aapl["existing"] is False
    assert _held(account_url) == {}


def test_unusable_average_price_rows_are_reported(account_url: str) -> None:
    body = _preview(account_url, "generic-average-price.csv").json()

    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [
        (7, "TSLA"),
        (8, "NVDA"),
        (9, None),
    ]


def test_committing_average_prices_saves_the_holdings(
    base_url: str, user_id: int, account_url: str
) -> None:
    import_id = _preview(account_url, "generic-average-price.csv").json()["import_id"]

    response = _commit(base_url, user_id, import_id)

    assert response.status_code == 200
    assert len(response.json()["positions"]) == 4
    held = _held(account_url)
    assert set(held) == {"AAPL", "MSFT", "VOD.L", "VWRL.L"}
    assert held["MSFT"] == (5, 310.40)
    assert held["VOD.L"] == (500, 72.5)


def test_only_the_chosen_tickers_are_committed(
    base_url: str, user_id: int, account_url: str
) -> None:
    import_id = _preview(account_url, "generic-average-price.csv").json()["import_id"]

    response = _commit(base_url, user_id, import_id, tickers=["MSFT", "VWRL.L"])

    assert response.status_code == 200
    assert _held(account_url) == {"MSFT": (5, 310.40), "VWRL.L": (25, 98.12)}


def test_a_ticker_not_in_the_file_is_unprocessable(
    base_url: str, user_id: int, account_url: str
) -> None:
    import_id = _preview(account_url, "generic-average-price.csv").json()["import_id"]

    response = _commit(base_url, user_id, import_id, tickers=["GOOG"])

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert _held(account_url) == {}


def test_the_same_file_is_refused_a_second_time(
    base_url: str, user_id: int, account_url: str
) -> None:
    import_id = _preview(account_url, "generic-average-price.csv").json()["import_id"]
    _commit(base_url, user_id, import_id)

    again = _preview(account_url, "generic-average-price.csv")

    assert again.status_code == 409


def test_a_preview_cannot_be_committed_twice(base_url: str, user_id: int, account_url: str) -> None:
    import_id = _preview(account_url, "generic-average-price.csv").json()["import_id"]
    _commit(base_url, user_id, import_id)

    assert _commit(base_url, user_id, import_id).status_code == 404


def test_a_trades_file_is_replayed_into_positions(account_url: str) -> None:
    response = _preview(account_url, "generic-trades.csv")

    assert response.status_code == 200
    body = response.json()
    assert (body["source"], body["kind"]) == ("trades", "trades")
    assert len(body["trades"]) == 6
    assert body["duplicates"] == []
    positions = {p["ticker"]: (p["quantity"], p["average_price"]) for p in body["positions"]}
    _assert_position(positions["AAPL"], 9, 184.3666667)
    _assert_position(positions["VOD.L"], 600, 69.4)
    _assert_position(positions["MSFT"], 4, 405.0)
    assert {t["currency"] for t in body["trades"] if t["ticker"] == "VOD.L"} == {"GBp"}


def test_bad_trade_rows_and_an_oversized_sell_are_reported(account_url: str) -> None:
    body = _preview(account_url, "generic-trades.csv").json()

    reasons = {row["ticker"]: row["reason"] for row in body["invalid_rows"]}
    assert reasons.keys() == {"MSFT", "TSLA", "NVDA"}
    assert "sells 10 but only 4 held on 2024-03-01" in reasons["MSFT"]
    assert "not a number" in reasons["TSLA"]
    assert "not YYYY-MM-DD" in reasons["NVDA"]


def test_committing_trades_records_the_valid_ones(
    base_url: str, user_id: int, account_url: str
) -> None:
    import_id = _preview(account_url, "generic-trades.csv").json()["import_id"]

    response = _commit(base_url, user_id, import_id)

    assert response.status_code == 200
    body = response.json()
    assert (body["trades_added"], body["duplicates_skipped"]) == (6, 0)
    assert [row["ticker"] for row in body["rejected"]] == ["MSFT"]
    held = _held(account_url)
    _assert_position(held["AAPL"], 9, 184.3666667)
    _assert_position(held["VOD.L"], 600, 69.4)
    _assert_position(held["MSFT"], 4, 405.0)
    assert "TSLA" not in held
    assert "NVDA" not in held


def test_an_unknown_source_is_unprocessable(account_url: str) -> None:
    response = _preview(account_url, "generic-trades.csv", source="bogus")

    assert response.status_code == 422


def test_an_unknown_account_is_not_found(base_url: str, user_id: int) -> None:
    response = httpx.post(
        f"{base_url}/api/v1/users/{user_id}/accounts/999999/imports",
        json={"source": "auto", "content": _csv("generic-trades.csv")},
    )

    assert response.status_code == 404
