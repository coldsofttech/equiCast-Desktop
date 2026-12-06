import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def base(client: TestClient, make_user) -> str:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        f"/api/v1/users/{user.id}/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    root = f"/api/v1/users/{user.id}/accounts/{account['id']}/holdings"
    client.post(root, json={"ticker": "AAPL", "quantity": 10, "average_price": 100})
    return f"{root}/AAPL/transactions"


TRADE = {"trade_date": "2024-01-02", "side": "BUY", "quantity": 10, "price": 200}


def test_a_holding_without_trades_lists_its_position_as_one_buy(
    client: TestClient, base: str
) -> None:
    body = client.get(base).json()
    assert body["total"] == 1
    assert body["items"][0]["opening"] is True
    assert body["items"][0]["total_value"] == 1000


def test_a_trade_is_added_changed_and_deleted(client: TestClient, base: str) -> None:
    created = client.post(base, json=TRADE)
    assert created.status_code == 201
    trade_id = created.json()["id"]
    assert client.get(base).json()["total"] == 2
    changed = client.put(f"{base}/{trade_id}", json={**TRADE, "price": 300})
    assert changed.status_code == 200
    edited = next(i for i in client.get(base).json()["items"] if i["id"] == trade_id)
    assert edited["original"]["price"] == 200
    assert client.delete(f"{base}/{trade_id}").status_code == 204
    assert client.get(base).json()["total"] == 1


def test_a_sell_of_shares_not_held_is_refused(client: TestClient, base: str) -> None:
    response = client.post(base, json={**TRADE, "side": "SELL", "quantity": 11})
    assert response.status_code == 422


def test_an_unknown_trade_is_not_found(client: TestClient, base: str) -> None:
    assert client.delete(f"{base}/999").status_code == 404


def test_a_page_is_limited(client: TestClient, base: str) -> None:
    for day in range(1, 7):
        client.post(base, json={**TRADE, "trade_date": f"2024-02-0{day}"})
    body = client.get(f"{base}?page=2&size=5").json()
    assert (body["total"], len(body["items"])) == (7, 2)
