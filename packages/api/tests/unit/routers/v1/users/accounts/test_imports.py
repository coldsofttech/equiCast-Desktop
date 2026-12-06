from typing import Any

import pytest
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users.accounts import imports as module

CSV = "ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\nbad,x,1\n"


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        f"/api/v1/users/{user.id}/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def preview_url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/imports"


def commit_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/{ids[0]}/imports/{import_id}/commit"


def holdings(client: TestClient, ids: tuple[int, int]) -> dict[str, tuple[float, float]]:
    rows = client.get(f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


def preview(client: TestClient, ids: tuple[int, int], content: str = CSV):  # type: ignore[no-untyped-def]
    return client.post(preview_url(ids), json={"source": "average_price", "content": content})


def test_the_import_store_is_created_once(monkeypatch: pytest.MonkeyPatch) -> None:
    created: list[int] = []

    def make() -> object:
        created.append(1)
        return object()

    monkeypatch.setattr(module, "ImportStore", make)
    module.get_import_store.cache_clear()
    try:
        assert module.get_import_store() is module.get_import_store()
        assert len(created) == 1
    finally:
        module.get_import_store.cache_clear()


def test_a_preview_lists_positions_and_bad_rows_and_saves_nothing(
    client: TestClient, ids: tuple[int, int]
) -> None:
    response = preview(client, ids)

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "average_price"
    assert [p["ticker"] for p in body["positions"]] == ["AAPL", "MSFT"]
    assert body["positions"][0] == {
        "ticker": "AAPL",
        "add_quantity": 2,
        "add_average_price": 100,
        "quantity": 2,
        "average_price": 100,
        "existing": False,
            "pie_id": 0,
    }
    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [(4, "bad")]
    assert holdings(client, ids) == {}


def test_a_commit_writes_every_position(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={})

    assert response.status_code == 200
    assert [p["ticker"] for p in response.json()["positions"]] == ["AAPL", "MSFT"]
    assert holdings(client, ids) == {"AAPL": (2, 100), "MSFT": (1, 50)}


def test_a_commit_can_take_only_chosen_tickers(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={"tickers": ["msft"]})

    assert response.status_code == 200
    assert holdings(client, ids) == {"MSFT": (1, 50)}


def test_a_ticker_not_in_the_file_is_refused(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={"tickers": ["TSLA"]})

    assert response.status_code == 422
    assert holdings(client, ids) == {}


def test_a_file_cannot_be_imported_twice(client: TestClient, ids: tuple[int, int]) -> None:
    first = preview(client, ids).json()["import_id"]
    second = preview(client, ids).json()["import_id"]
    client.post(commit_url(ids, first), json={})

    assert preview(client, ids).status_code == 409
    assert client.post(commit_url(ids, second), json={}).status_code == 409


def test_an_unknown_import_is_not_found(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.post(commit_url(ids, "nope"), json={}).status_code == 404


def test_an_unknown_account_is_not_found(client: TestClient, ids: tuple[int, int]) -> None:
    response = client.post(
        f"/api/v1/users/{ids[0]}/accounts/999/imports",
        json={"source": "average_price", "content": CSV},
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"source": "nope", "content": CSV},
        {"source": "average_price", "content": "ticker,average_price\nAAPL,1\n"},
    ],
)
def test_an_unusable_file_is_unprocessable(
    client: TestClient, ids: tuple[int, int], body: dict[str, str]
) -> None:
    assert client.post(preview_url(ids), json=body).status_code == 422


TRADES = (
    "date,ticker,type,no_of_shares,price_native,external_id\n"
    "2024-01-01,AAPL,BUY,10,100,a\n"
    "2024-02-01,AAPL,SELL,4,150,b\n"
    "2024-03-01,MSFT,SELL,1,50,c\n"
)
OVERLAP = (
    "date,ticker,type,no_of_shares,price_native,external_id\n"
    "2024-02-01,AAPL,SELL,4,150,b\n"
    "2024-04-01,AAPL,BUY,4,200,d\n"
)


def test_a_trades_file_is_detected_and_replayed(client: TestClient, ids: tuple[int, int]) -> None:
    response = client.post(preview_url(ids), json={"source": "auto", "content": TRADES})

    body = response.json()
    assert (body["source"], body["kind"]) == ("trades", "trades")
    assert [t["trade_date"] for t in body["trades"]] == ["2024-01-01", "2024-02-01"]
    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [(4, "MSFT")]
    assert holdings(client, ids) == {}

    committed = client.post(commit_url(ids, body["import_id"]), json={}).json()
    assert committed["trades_added"] == 2
    assert holdings(client, ids) == {"AAPL": (6, 100)}


def test_overlapping_trade_files_skip_what_is_already_there(
    client: TestClient, ids: tuple[int, int]
) -> None:
    first = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()
    client.post(commit_url(ids, first["import_id"]), json={})

    second = client.post(preview_url(ids), json={"source": "trades", "content": OVERLAP}).json()
    assert len(second["duplicates"]) == 1
    committed = client.post(commit_url(ids, second["import_id"]), json={}).json()

    assert (committed["trades_added"], committed["duplicates_skipped"]) == (1, 1)
    assert holdings(client, ids)["AAPL"][0] == 10


# --- Trading 212 and ticker mapping -------------------------------------------------------------

T212 = (
    "Action,Time,ISIN,Ticker,Name,ID,No. of shares,Price / share,Currency (Price / share),"
    "Exchange rate\n"
    "Deposit,2024-01-01 09:00:00,,,,D1,,,,\n"
    "Market buy,2024-01-05 10:00:00,IE00B3XXRP09,VUSA,Vanguard,E1,3,68.2,GBX,1.0\n"
    "Market buy,2024-01-06 10:00:00,US0378331005,AAPL,Apple,E2,2,130,USD,1.25\n"
    "Stock split open,2024-02-01 08:00:00,US0378331005,AAPL,Apple,S1,,,,\n"
)


def t212(client: TestClient, ids: tuple[int, int], content: str = T212) -> Any:
    return client.post(preview_url(ids), json={"source": "auto", "content": content})


def test_a_trading212_preview_maps_tickers_and_reports_the_rest(
    client: TestClient, ids: tuple[int, int], market: Any
) -> None:
    body = t212(client, ids).json()

    assert (body["source"], body["kind"]) == ("trading212", "trades")
    assert {i["source_ticker"]: (i["symbol"], i["match"]) for i in body["instruments"]} == {
        "VUSA": ("VUSA.L", "ticker"),
        "AAPL": ("AAPL", "ticker"),
    }
    assert body["skipped"] == {"Deposit": 1, "Stock split open": 1}
    assert [(a["ticker"], a["action"]) for a in body["corporate_actions"]] == [
        ("AAPL", "Stock split open")
    ]
    assert [t["ticker"] for t in body["trades"]] == ["VUSA.L", "AAPL"]
    assert market.called("search") == [("IE00B3XXRP09", 5), ("US0378331005", 5)]


def test_a_failing_market_search_leaves_the_guess(
    client: TestClient, ids: tuple[int, int], market: Any
) -> None:
    from equicast_market import MarketDataError

    market.results["search"] = MarketDataError("offline")

    body = t212(client, ids).json()

    assert {i["symbol"] for i in body["instruments"]} == {"VUSA.L", "AAPL"}


def test_a_commit_takes_chosen_symbols_and_remembers_them(
    client: TestClient, ids: tuple[int, int]
) -> None:
    content = T212.replace("GBX", "CHF")
    body = t212(client, ids, content).json()
    assert [i["symbol"] for i in body["instruments"]] == [None, "AAPL"]

    response = client.post(
        commit_url(ids, body["import_id"]), json={"mappings": {"VUSA": "VUSA.SW"}}
    )

    assert response.status_code == 200
    assert response.json()["unresolved"] == []
    assert set(holdings(client, ids)) == {"VUSA.SW", "AAPL"}
    saved = client.get(f"/api/v1/users/{ids[0]}/ticker-mappings").json()
    assert {(m["source_ticker"], m["symbol"]) for m in saved} == {
        ("VUSA", "VUSA.SW"),
        ("AAPL", "AAPL"),
    }


def test_an_unmapped_instrument_is_left_out_and_reported(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids, T212.replace("GBX", "CHF")).json()

    response = client.post(commit_url(ids, body["import_id"]), json={})

    assert response.json()["unresolved"] == ["VUSA"]
    assert set(holdings(client, ids)) == {"AAPL"}


def test_a_mapping_for_a_ticker_not_in_the_file_is_refused(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids).json()

    response = client.post(commit_url(ids, body["import_id"]), json={"mappings": {"NOPE": "X"}})

    assert response.status_code == 422
    assert holdings(client, ids) == {}


# --- cost basis ---------------------------------------------------------------------------------


def set_transaction_type(stores: Any, value: str) -> None:
    from equicast.db import Database
    from sqlalchemy import text

    with Database(stores.path).engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = :value"), {"value": value})


def test_a_trades_file_in_an_average_cost_account_carries_a_note(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()

    assert [n.startswith("Your transaction type is average cost") for n in body["notes"]] == [True]
    assert preview(client, ids).json()["notes"] == []


def test_a_positions_file_is_unprocessable_in_a_per_transaction_account(
    client: TestClient, ids: tuple[int, int], stores: Any
) -> None:
    set_transaction_type(stores, "per_transaction")

    response = preview(client, ids)

    assert response.status_code == 422
    assert "per transaction" in response.json()["detail"]


def test_a_trades_file_in_a_per_transaction_account_has_no_note(
    client: TestClient, ids: tuple[int, int], stores: Any
) -> None:
    set_transaction_type(stores, "per_transaction")

    body = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()

    assert body["notes"] == []


# --- remap --------------------------------------------------------------------------------------


def remap_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/{ids[0]}/imports/{import_id}/remap"


def test_remap_previews_again_with_the_chosen_symbols_and_saves_nothing(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids, T212.replace("GBX", "CHF")).json()
    assert [i["symbol"] for i in body["instruments"]] == [None, "AAPL"]

    response = client.post(
        remap_url(ids, body["import_id"]), json={"mappings": {"VUSA": "vusa.sw"}}
    )

    assert response.status_code == 200
    again = response.json()
    assert again["import_id"] == body["import_id"]
    assert [i["symbol"] for i in again["instruments"]] == ["VUSA.SW", "AAPL"]
    assert [t["ticker"] for t in again["trades"]] == ["VUSA.SW", "AAPL"]
    assert holdings(client, ids) == {}
    assert client.get(f"/api/v1/users/{ids[0]}/ticker-mappings").json() == []


def test_remap_errors(client: TestClient, ids: tuple[int, int]) -> None:
    body = t212(client, ids).json()

    assert client.post(remap_url(ids, "nope"), json={}).status_code == 404
    bad = client.post(remap_url(ids, body["import_id"]), json={"mappings": {"NOPE": "X"}})
    assert bad.status_code == 422


# --- a file imported in parts -------------------------------------------------------------------


def test_the_rest_of_a_partly_imported_file_is_previewed_again(
    client: TestClient, ids: tuple[int, int]
) -> None:
    first = preview(client, ids).json()
    client.post(commit_url(ids, first["import_id"]), json={"tickers": ["MSFT"]})

    again = preview(client, ids)

    assert again.status_code == 200
    body = again.json()
    assert [p["ticker"] for p in body["positions"]] == ["AAPL"]
    assert body["already_imported"] == ["MSFT"]
    client.post(commit_url(ids, body["import_id"]), json={})
    assert holdings(client, ids) == {"AAPL": (2, 100), "MSFT": (1, 50)}


def test_a_file_with_every_ticker_imported_is_conflict(
    client: TestClient, ids: tuple[int, int]
) -> None:
    client.post(commit_url(ids, preview(client, ids).json()["import_id"]), json={})

    assert preview(client, ids).status_code == 409
