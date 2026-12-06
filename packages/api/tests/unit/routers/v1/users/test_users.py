import base64
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest
from equicast import User
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users import users as module
from equicast_api.routers.v1.users.users import _decode_picture, picture_data_url, user_response

PNG = b"\x89PNG\r\n"
PNG_URL = "data:image/png;base64," + base64.b64encode(PNG).decode()


def url(user_id: int, tail: str = "") -> str:
    return f"/api/v1/users/{user_id}{tail}"


# --- helpers ------------------------------------------------------------------------------------


def test_no_picture_gives_no_data_url() -> None:
    assert picture_data_url(None, None) is None
    assert picture_data_url(None, "image/png") is None


def test_a_picture_becomes_a_base64_data_url() -> None:
    assert picture_data_url(PNG, "image/png") == PNG_URL


def test_user_response_copies_every_field() -> None:
    user = User(
        7,
        "alice",
        "Alice",
        "Smith",
        PNG,
        "image/png",
        "USD",
        "per_transaction",
        "UK",
        "higher",
        7,
        15,
        "1Y",
        "yahoo_finance",
    )
    body = user_response(user).model_dump()
    assert body == {
        "id": 7,
        "username": "alice",
        "first_name": "Alice",
        "last_name": "Smith",
        "picture": PNG_URL,
        "currency": "USD",
        "transaction_type": "per_transaction",
        "tax_residency": "UK",
        "income_tax_band": "higher",
        "news_days": 7,
        "market_provider": "yahoo_finance",
        "live_refresh_minutes": 15,
        "default_period": "1Y",
        "screener_show_all": False,
    }


def test_user_response_never_includes_credentials() -> None:
    assert not {"salt", "password_hash", "password"} & set(user_response(User(1, "a")).model_dump())


def test_decoding_nothing() -> None:
    assert _decode_picture(None) == (None, None)


def test_decoding_a_data_url() -> None:
    assert _decode_picture(PNG_URL) == (PNG, "image/png")


@pytest.mark.parametrize(
    "bad",
    ["", "image/png;base64,AAAA", "data:image/png,AAAA", "plain text"],
)
def test_a_malformed_data_url_is_refused(bad: str) -> None:
    with pytest.raises(ValueError, match="base64 data URL"):
        _decode_picture(bad)


def test_invalid_base64_is_refused() -> None:
    with pytest.raises(ValueError, match="not valid base64"):
        _decode_picture("data:image/png;base64,@@@@")


def test_the_dependency_builds_one_store_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    module.get_user_store.cache_clear()
    module.get_settings_store.cache_clear()
    assert module.get_user_store() is module.get_user_store()
    assert module.get_settings_store() is module.get_settings_store()


# --- profile ------------------------------------------------------------------------------------


def test_the_profile_can_be_updated(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    response = client.put(
        url(user.id, "/profile"),
        json={
            "username": "alice2",
            "first_name": "Alice",
            "last_name": "Smith",
            "picture": PNG_URL,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["username"], body["first_name"], body["last_name"]) == ("alice2", "Alice", "Smith")
    assert body["picture"] == PNG_URL


def test_the_picture_can_be_removed(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    client.put(url(user.id, "/profile"), json={"username": "alice", "picture": PNG_URL})
    body = client.put(url(user.id, "/profile"), json={"username": "alice", "picture": None}).json()
    assert body["picture"] is None


def test_the_profile_is_stored(
    client: TestClient, make_user: Callable[..., Any], stores: SimpleNamespace
) -> None:
    user = make_user()
    client.put(url(user.id, "/profile"), json={"username": "alice", "picture": PNG_URL})
    assert stores.users.profiles() == [("alice", PNG, "image/png")]


def test_an_unknown_user_profile_is_404(client: TestClient) -> None:
    assert client.put(url(999, "/profile"), json={"username": "x"}).status_code == 404


def test_a_name_taken_by_another_user_is_409(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user("alice")
    bob = make_user("bob")
    assert client.put(url(bob.id, "/profile"), json={"username": "ALICE"}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"username": ""},
        {"username": "alice", "picture": "not a data url"},
        {"username": "alice", "picture": "data:image/png;base64,@@@@"},
        {"username": "alice", "picture": "data:image/gif;base64,AAAA"},
        {"username": "x" * 101},
        {"username": "alice", "first_name": "x" * 101},
        {},
    ],
)
def test_an_invalid_profile_is_422(
    client: TestClient, make_user: Callable[..., Any], body: dict[str, object]
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/profile"), json=body).status_code == 422


def test_a_non_numeric_user_id_is_422(client: TestClient) -> None:
    assert client.put("/api/v1/users/abc/profile", json={"username": "x"}).status_code == 422


# --- settings -----------------------------------------------------------------------------------

SETTINGS = {
    "currency": "USD",
    "transaction_type": "per_transaction",
    "tax_residency": "UK",
    "income_tax_band": "higher",
    "news_days": 7,
    "market_provider": "yahoo_finance",
    "live_refresh_minutes": 15,
    "default_period": "1Y",
}


def test_settings_can_be_updated(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    response = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert response.status_code == 200
    body = response.json()
    assert {key: body[key] for key in SETTINGS} == SETTINGS


def test_the_transaction_type_cannot_change_while_shares_are_held(
    client: TestClient, make_user: Callable[..., Any], stores: Any
) -> None:
    user = make_user()
    account = stores.accounts.create(user.id, "ISA", "ISA")
    stores.holdings.add(user.id, account.id, "AAPL", quantity=2, average_price=10)

    response = client.put(url(user.id, "/settings"), json=SETTINGS)

    assert response.status_code == 422
    assert "transaction type cannot be changed" in response.json()["detail"]
    same_type = {**SETTINGS, "transaction_type": "average_cost"}
    assert client.put(url(user.id, "/settings"), json=same_type).status_code == 200


def test_settings_have_defaults_for_the_market_part(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    minimal = {
        k: SETTINGS[k] for k in ("currency", "transaction_type", "tax_residency", "income_tax_band")
    }
    body = client.put(url(user.id, "/settings"), json=minimal).json()
    assert (body["news_days"], body["live_refresh_minutes"], body["default_period"]) == (
        30,
        5,
        "MAX",
    )


def test_the_screener_choice_is_kept_unless_it_is_sent(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    shown = client.put(url(user.id, "/settings"), json={**SETTINGS, "screener_show_all": True})
    assert shown.json()["screener_show_all"] is True
    kept = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert kept.json()["screener_show_all"] is True
    hidden = client.put(url(user.id, "/settings"), json={**SETTINGS, "screener_show_all": False})
    assert hidden.json()["screener_show_all"] is False


def test_settings_are_stored(
    client: TestClient, make_user: Callable[..., Any], stores: SimpleNamespace
) -> None:
    user = make_user()
    client.put(url(user.id, "/settings"), json=SETTINGS)
    assert stores.users.authenticate("alice", "correct horse").currency == "USD"


def test_settings_of_an_unknown_user_are_404(client: TestClient) -> None:
    assert client.put(url(999, "/settings"), json=SETTINGS).status_code == 404


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("currency", "JPY"),
        ("transaction_type", "fifo"),
        ("tax_residency", "US"),
        ("income_tax_band", "super"),
        ("news_days", 5),
        ("market_provider", "bloomberg"),
        ("live_refresh_minutes", 0),
        ("live_refresh_minutes", 61),
        ("default_period", "5D"),
    ],
)
def test_an_unsupported_choice_is_422(
    client: TestClient, make_user: Callable[..., Any], field: str, value: object
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/settings"), json={**SETTINGS, field: value}).status_code == 422


# --- password -----------------------------------------------------------------------------------


def test_the_password_can_be_changed(
    client: TestClient, make_user: Callable[..., Any], stores: SimpleNamespace
) -> None:
    user = make_user()
    response = client.put(
        url(user.id, "/password"),
        json={"current_password": "correct horse", "new_password": "another horse"},
    )
    assert response.status_code == 204
    assert response.content == b""
    assert stores.users.authenticate("alice", "another horse").id == user.id


def test_a_wrong_current_password_is_401(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    body = {"current_password": "wrong horse", "new_password": "another horse"}
    assert client.put(url(user.id, "/password"), json=body).status_code == 401


def test_an_unknown_user_password_is_404(client: TestClient) -> None:
    body = {"current_password": "a" * 8, "new_password": "b" * 8}
    assert client.put(url(999, "/password"), json=body).status_code == 404


def test_a_short_or_reused_new_password_is_422(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    short = {"current_password": "correct horse", "new_password": "short"}
    same = {"current_password": "correct horse", "new_password": "correct horse"}
    assert client.put(url(user.id, "/password"), json=short).status_code == 422
    assert client.put(url(user.id, "/password"), json=same).status_code == 422


def test_too_long_passwords_are_422(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    body = {"current_password": "correct horse", "new_password": "p" * 201}
    assert client.put(url(user.id, "/password"), json=body).status_code == 422


# --- security questions -------------------------------------------------------------------------


def test_the_chosen_questions_can_be_read(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [0, 1, 2]}


def test_no_questions_are_an_empty_list(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user(recovery=False)
    assert client.get(url(user.id, "/recovery")).json() == {"questions": []}


def test_the_questions_of_an_unknown_user_are_404(client: TestClient) -> None:
    assert client.get(url(999, "/recovery")).status_code == 404


def test_the_questions_can_be_set_and_replaced(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user(recovery=False)
    body = {
        "recovery": [
            {"question": 3, "answer": "a book"},
            {"question": 4, "answer": "acme"},
            {"question": 0, "answer": "fido"},
        ]
    }
    assert client.put(url(user.id, "/recovery"), json=body).status_code == 204
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [3, 4, 0]}


def test_questions_for_an_unknown_user_are_404(client: TestClient) -> None:
    body = {"recovery": [{"question": 0, "answer": "a"}] * 3}
    assert client.put(url(999, "/recovery"), json=body).status_code == 404


@pytest.mark.parametrize(
    "recovery",
    [
        [],
        [{"question": 0, "answer": "a"}] * 2,
        [{"question": 0, "answer": "a"}] * 4,
        [{"question": 7, "answer": "a"}] * 3,
        [{"question": 0, "answer": " "}] * 3,
        [{"question": 0, "answer": "a" * 101}] * 3,
    ],
)
def test_invalid_questions_are_422(
    client: TestClient, make_user: Callable[..., Any], recovery: list[dict[str, object]]
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/recovery"), json={"recovery": recovery}).status_code == 422
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [0, 1, 2]}


# --- delete -------------------------------------------------------------------------------------


def test_an_account_is_deleted_with_its_password(
    client: TestClient, make_user: Callable[..., Any], stores: SimpleNamespace
) -> None:
    user = make_user()
    response = client.request("DELETE", url(user.id), json={"password": "correct horse"})
    assert response.status_code == 204
    assert stores.users.has_users() is False


def test_a_wrong_password_keeps_the_account(
    client: TestClient, make_user: Callable[..., Any], stores: SimpleNamespace
) -> None:
    user = make_user()
    assert (
        client.request("DELETE", url(user.id), json={"password": "wrong horse"}).status_code == 401
    )
    assert stores.users.has_users() is True


def test_deleting_an_unknown_user_is_404(client: TestClient) -> None:
    assert client.request("DELETE", url(999), json={"password": "x"}).status_code == 404


def test_deleting_needs_a_password(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    assert client.request("DELETE", url(user.id), json={}).status_code == 422


def test_a_settings_value_the_store_refuses_is_422(
    client: TestClient,
    make_user: Callable[..., Any],
    stores: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*args: object) -> None:
        raise ValueError("not a supported choice")

    monkeypatch.setattr(stores.settings, "update", refuse)
    user = make_user()
    response = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert response.status_code == 422
    assert "not a supported choice" in response.text
