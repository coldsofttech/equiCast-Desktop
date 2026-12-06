from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest
from equicast_market import IntradaySeries, MarketDataError, PriceBar
from equicast_market.models.intraday_bar import IntradayBar
from fastapi.testclient import TestClient

Ids = tuple[int, int, int]


def bar(day: str, close: float) -> PriceBar:
    return PriceBar(date.fromisoformat(day), close, close, close, close, 0)


@pytest.fixture
def ids(client: TestClient, make_user, stores: SimpleNamespace) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = f"/api/v1/users/{user.id}/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    found = (int(user.id), int(account["id"]), int(pie["id"]))
    stores.transactions.add(found[0], found[1], "AAPL", "2026-01-02", "BUY", 2, 10, None, found[2])
    return found


def url(ids: Ids, suffix: str = "") -> str:
    return f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/pies/{ids[2]}/value-history{suffix}"


def test_the_daily_value_is_the_position_at_each_close(client: TestClient, ids: Ids, market, live) -> None:  # type: ignore[no-untyped-def]
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    market.results["history"] = [bar("2026-01-01", 5), bar("2026-01-02", 6), bar("2026-01-03", 7)]
    body = client.get(url(ids)).json()
    assert body["dates"] == ["2026-01-02", "2026-01-03"]
    assert body["close"] == [12, 14]
    assert body["invested"] == [20, 20]


def test_a_missing_pie_is_404(client: TestClient, ids: Ids) -> None:
    other = (ids[0], ids[1], ids[2] + 99)
    assert client.get(url(other)).status_code == 404


def test_a_vendor_failure_is_skipped_so_only_cost_remains(
    client: TestClient, ids: Ids, market  # type: ignore[no-untyped-def]
) -> None:
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    market.results["history"] = MarketDataError("down")
    assert client.get(url(ids)).json()["dates"] == []


def test_intraday_values_use_the_bar_times(client: TestClient, ids: Ids, market) -> None:  # type: ignore[no-untyped-def]
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    time = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)
    market.results["intraday"] = IntradaySeries([IntradayBar(time, 8, 8, 8, 8, 0)])
    body = client.get(url(ids, "/intraday?interval=5m")).json()
    assert body["times"] == [time.isoformat()]
    assert body["close"] == [16]
    assert body["invested"] == [20]
