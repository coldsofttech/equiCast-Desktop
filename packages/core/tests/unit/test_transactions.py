from pathlib import Path

import pytest

from equicast import (
    AccountStore,
    HoldingStore,
    NotFoundError,
    TransactionStore,
    UserStore,
    ValidationError,
)
from equicast.security import passwords as password_module


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        self.user = UserStore(path).register("alice", "correct horse").id
        self.account = AccountStore(path).create(self.user, "My ISA", "ISA").id
        self.holdings = HoldingStore(path)
        self.holdings.add(self.user, self.account, "AAPL", quantity=10, average_price=100)
        self.trades = TransactionStore(path)

    def held(self) -> tuple[float, float]:
        holding = self.holdings.for_account(self.user, self.account)[0]
        return holding.quantity, holding.average_price

    def page(self) -> list:
        return self.trades.for_holding(self.user, self.account, "AAPL").items


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "transactions.db")


def test_a_holding_without_trades_shows_its_position_as_one_buy(world: World) -> None:
    (row,) = world.page()
    assert (row.side, row.quantity, row.cost_price, row.opening) == ("BUY", 10, 100, True)


def test_adding_a_trade_updates_the_holding(world: World) -> None:
    world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "buy", 10, 200)
    assert world.held() == (20, 150)
    assert len(world.page()) == 2


def test_editing_a_trade_keeps_what_it_was(world: World) -> None:
    trade = world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "BUY", 10, 200)
    world.trades.update(world.user, world.account, "AAPL", trade, "2024-01-02", "BUY", 10, 300)
    edited = next(row for row in world.page() if row.id == trade)
    assert edited.price == 300
    assert edited.original is not None
    assert edited.original.price == 200


def test_editing_an_opening_balance_records_it_as_a_trade(world: World) -> None:
    (opening,) = world.page()
    world.trades.update(world.user, world.account, "AAPL", opening.id, "2024-01-01", "BUY", 5, 80)
    assert world.held() == (5, 80)
    (row,) = world.page()
    assert row.id > 0
    assert not row.opening or row.trade_date == "2024-01-01"


def test_deleting_a_trade_hides_it_and_updates_the_holding(world: World) -> None:
    trade = world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "BUY", 10, 200)
    world.trades.delete(world.user, world.account, "AAPL", trade)
    assert all(row.id != trade for row in world.page())
    assert world.held()[0] == 10


def test_an_oversell_is_rejected_and_changes_nothing(world: World) -> None:
    with pytest.raises(ValidationError):
        world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "SELL", 11, 100)
    assert world.held() == (10, 100)


def test_pages(world: World) -> None:
    for day in range(1, 8):
        world.trades.add(world.user, world.account, "AAPL", f"2024-01-0{day}", "BUY", 1, 100)
    first = world.trades.for_holding(world.user, world.account, "AAPL", 1, 5)
    second = world.trades.for_holding(world.user, world.account, "AAPL", 2, 5)
    assert (first.total, len(first.items), len(second.items)) == (8, 5, 3)


def test_an_unknown_trade_is_not_found(world: World) -> None:
    with pytest.raises(NotFoundError):
        world.trades.delete(world.user, world.account, "AAPL", 999)


def test_balance_and_realised_profit_follow_the_trades(world: World) -> None:
    world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "BUY", 10, 120)
    world.trades.add(world.user, world.account, "AAPL", "2024-01-03", "SELL", 5, 130)
    sells = world.trades.for_holding(world.user, world.account, "AAPL", side="SELL").items
    assert [(t.balance, t.realised) for t in sells] == [(15, 100.0)]
    by_balance = world.trades.for_holding(
        world.user, world.account, "AAPL", sort="balance", ascending=True
    )
    assert [t.balance for t in by_balance.items] == [10, 15, 20]
    assert by_balance.items[0].realised is None


def test_an_account_lists_the_trades_of_every_holding(world: World) -> None:
    world.holdings.add(world.user, world.account, "MSFT", quantity=4, average_price=50)
    world.trades.add(world.user, world.account, "AAPL", "2024-01-02", "BUY", 10, 120)
    found = world.trades.for_scope(world.user, world.account)
    assert found.total == 3
    assert {(t.ticker, t.balance) for t in found.items} == {("AAPL", 10), ("AAPL", 20), ("MSFT", 4)}


def test_an_unknown_pie_is_not_found(world: World) -> None:
    with pytest.raises(NotFoundError):
        world.trades.for_scope(world.user, world.account, pie_id=999)
