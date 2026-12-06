"""Fixtures for the router tests: real stores on a temporary database, and a fake market."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from equicast import (
    AccountStore,
    AppSettingsStore,
    HoldingStore,
    ImportStore,
    IsinStore,
    PieHistory,
    PieStore,
    SettingsStore,
    TickerMapper,
    TransactionStore,
    UserStore,
)
from equicast.community import CommunityIsinList
from equicast.security import passwords
from equicast_market import IntradaySeries
from fastapi.testclient import TestClient

from equicast_api.config import get_settings
from equicast_api.main import create_app
from equicast_api.routers.v1.logs import get_app_settings
from equicast_api.routers.v1.market.common import (
    get_live_quotes,
    get_market_search,
    get_screener_store,
    get_screener_sync,
    get_shared_market,
    get_user_guid,
)
from equicast_api.routers.v1.users.accounts.accounts import get_account_store
from equicast_api.routers.v1.users.accounts.holdings import get_holding_store
from equicast_api.routers.v1.users.accounts.transactions import get_transaction_store
from equicast_api.routers.v1.users.accounts.imports import get_import_store
from equicast_api.routers.v1.users.accounts.pie_history import get_pie_history
from equicast_api.routers.v1.users.accounts.pies import get_pie_store
from equicast_api.routers.v1.users.isin import get_isin_store
from equicast_api.routers.v1.users.ticker_mappings import get_ticker_mapper
from equicast_api.routers.v1.users.users import get_settings_store, get_user_store


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cheap scrypt, so tests that sign people in stay quick."""
    monkeypatch.setitem(passwords._SCRYPT, "n", 2**4)


class FakeMarket:
    """Stands in for ``MarketSearch``: answers from ``results`` and records every call.

    A result that is an exception is raised instead of returned.
    """

    def __init__(self) -> None:
        self.results: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...]]] = []

    def _call(self, name: str, *args: Any) -> Any:
        self.calls.append((name, args))
        value = self.results.get(name)
        if isinstance(value, Exception):
            raise value
        return value

    def called(self, name: str) -> list[tuple[Any, ...]]:
        return [args for called, args in self.calls if called == name]

    def search(self, q: str, limit: int = 10) -> Any:
        return self._call("search", q, limit) or []

    def quote(self, symbol: str) -> Any:
        return self._call("quote", symbol)

    def details(self, symbol: str) -> Any:
        return self._call("details", symbol)

    def market_open(self, symbol: str) -> Any:
        return self._call("market_open", symbol)

    def cagr(self, symbol: str) -> Any:
        return self._call("cagr", symbol) or {}

    def history(self, symbol: str) -> Any:
        return self._call("history", symbol) or []

    def intraday(self, symbol: str, interval: str = "1h") -> Any:
        return self._call("intraday", symbol, interval) or IntradaySeries()

    def stats(self, symbol: str) -> Any:
        return self._call("stats", symbol)

    def profile(self, symbol: str) -> Any:
        return self._call("profile", symbol)

    def pressure(self, symbol: str) -> Any:
        return self._call("pressure", symbol)

    def news(self, symbol: str, days: int = 30) -> Any:
        return self._call("news", symbol, days) or []

    def dividends(self, symbol: str, currency: str) -> Any:
        return self._call("dividends", symbol, currency) or []

    def events(self, symbol: str) -> Any:
        return self._call("events", symbol) or []

    def icon(self, website: str) -> Any:
        return self._call("icon", website)

    def clear_cache(self) -> None:
        self._call("clear_cache")


class FakeLive:
    """Stands in for ``LiveQuotes``."""

    def __init__(self) -> None:
        self.answer: tuple[Any, Any] = (None, None)
        self.calls: list[tuple[str, str, int]] = []

    def watch(self, provider: str, symbol: str, minutes: int) -> tuple[Any, Any]:
        self.calls.append((provider, symbol, minutes))
        return self.answer


@pytest.fixture
def stores(tmp_path: Path) -> SimpleNamespace:
    """Every store, on one temporary database."""
    path = tmp_path / "api.db"
    isin_list = CommunityIsinList(tmp_path / "isin.json", seed_path=tmp_path / "none.json")
    return SimpleNamespace(
        path=path,
        users=UserStore(path),
        settings=SettingsStore(path),
        accounts=AccountStore(path),
        holdings=HoldingStore(path),
        imports=ImportStore(path),
        pies=PieStore(path),
        pie_history=PieHistory(path),
        transactions=TransactionStore(path),
        isins=IsinStore(path, isin_list),
        isin_list=isin_list,
        mapper=TickerMapper(path),
        app_settings=AppSettingsStore(path),
    )


@pytest.fixture
def market() -> FakeMarket:
    return FakeMarket()


@pytest.fixture
def live() -> FakeLive:
    return FakeLive()


@pytest.fixture
def client(
    stores: SimpleNamespace,
    market: FakeMarket,
    live: FakeLive,
    monkeypatch: pytest.MonkeyPatch,
) -> TestClient:
    """An app whose stores, market and live prices are the fakes above."""
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    get_settings.cache_clear()
    app = create_app()
    app.dependency_overrides[get_user_store] = lambda: stores.users
    app.dependency_overrides[get_settings_store] = lambda: stores.settings
    app.dependency_overrides[get_account_store] = lambda: stores.accounts
    app.dependency_overrides[get_holding_store] = lambda: stores.holdings
    app.dependency_overrides[get_import_store] = lambda: stores.imports
    app.dependency_overrides[get_pie_store] = lambda: stores.pies
    app.dependency_overrides[get_pie_history] = lambda: stores.pie_history
    app.dependency_overrides[get_transaction_store] = lambda: stores.transactions
    app.dependency_overrides[get_isin_store] = lambda: stores.isins
    app.dependency_overrides[get_ticker_mapper] = lambda: stores.mapper
    app.dependency_overrides[get_app_settings] = lambda: stores.app_settings
    app.dependency_overrides[get_user_guid] = lambda: "test-user"
    app.dependency_overrides[get_market_search] = lambda: market
    app.dependency_overrides[get_shared_market] = lambda: market
    app.dependency_overrides[get_live_quotes] = lambda: live
    return TestClient(app)


@pytest.fixture
def make_user(stores: SimpleNamespace) -> Callable[..., Any]:
    def build(name: str = "alice", password: str = "correct horse", recovery: bool = True) -> Any:  # noqa: S107
        answers = [(0, "Tom and Jerry"), (1, "Springfield"), (2, "Rex")] if recovery else None
        return stores.users.register(name, password, answers)

    return build


__all__ = ["FakeLive", "FakeMarket", "get_screener_store", "get_screener_sync"]
