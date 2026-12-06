from types import SimpleNamespace

import pytest
from equicast.ticker_mapping import ImportInstrument
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users import ticker_mappings as module


def url(user_id: int = 1, mapping_id: int | None = None) -> str:
    base = f"/api/v1/users/{user_id}/ticker-mappings"
    return base if mapping_id is None else f"{base}/{mapping_id}"


@pytest.fixture
def saved(stores: SimpleNamespace) -> None:
    stores.mapper.save(
        1,
        "trading212",
        [
            ImportInstrument("VUSA", "IE00B3XXRP09", "GBp", "VUSA.L", "ticker"),
            ImportInstrument("AAPL", "US0378331005", "USD", "AAPL", "ticker"),
        ],
    )


def test_the_dependency_builds_one_mapper_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    made: list[int] = []

    def make() -> object:
        made.append(1)
        return object()

    monkeypatch.setattr(module, "TickerMapper", make)
    module.get_ticker_mapper.cache_clear()
    try:
        assert module.get_ticker_mapper() is module.get_ticker_mapper()
        assert len(made) == 1
    finally:
        module.get_ticker_mapper.cache_clear()


def test_mappings_are_listed_and_searched(client: TestClient, saved: None) -> None:
    rows = client.get(url()).json()

    assert [r["source_ticker"] for r in rows] == ["AAPL", "VUSA"]
    assert rows[1] == {
        "id": rows[1]["id"],
        "source": "trading212",
        "source_ticker": "VUSA",
        "isin": "IE00B3XXRP09",
        "symbol": "VUSA.L",
        "exchange": "",
        "currency": "GBp",
        "updated_at": rows[1]["updated_at"],
    }
    assert [r["symbol"] for r in client.get(url(), params={"q": "vus"}).json()] == ["VUSA.L"]
    assert client.get(url(user_id=2)).json() == []


def test_a_mapping_can_be_changed_and_deleted(client: TestClient, saved: None) -> None:
    (vusa,) = client.get(url(), params={"q": "vusa"}).json()

    changed = client.put(url(mapping_id=vusa["id"]), json={"symbol": "VUSA.AS"})
    deleted = client.delete(url(mapping_id=vusa["id"]))

    assert (changed.status_code, changed.json()["symbol"]) == (200, "VUSA.AS")
    assert deleted.status_code == 204
    assert [r["source_ticker"] for r in client.get(url()).json()] == ["AAPL"]


def test_an_unknown_mapping_is_not_found(client: TestClient, saved: None) -> None:
    assert client.put(url(mapping_id=999), json={"symbol": "X"}).status_code == 404
    assert client.delete(url(mapping_id=999)).status_code == 404


def test_another_users_mapping_is_not_found(client: TestClient, saved: None) -> None:
    (row,) = client.get(url(), params={"q": "vusa"}).json()

    assert client.put(url(user_id=2, mapping_id=row["id"]), json={"symbol": "X"}).status_code == 404
    assert client.delete(url(user_id=2, mapping_id=row["id"])).status_code == 404


def test_an_empty_symbol_is_unprocessable(client: TestClient, saved: None) -> None:
    (row,) = client.get(url(), params={"q": "vusa"}).json()

    assert client.put(url(mapping_id=row["id"]), json={"symbol": " "}).status_code == 422
