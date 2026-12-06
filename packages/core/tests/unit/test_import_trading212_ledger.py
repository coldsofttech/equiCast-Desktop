from pathlib import Path

import pytest
from sqlalchemy import text

from equicast import (
    AccountStore,
    DuplicateImportError,
    HoldingStore,
    ImportStore,
    UserStore,
    ValidationError,
)
from equicast.db import Database, ImportRepository
from equicast.security import passwords as password_module

FIXTURES = Path(__file__).parents[4] / "tests" / "fixtures" / "imports" / "trading212"
Y2023 = (FIXTURES / "trading212-2023.csv").read_bytes()
Y2024 = (FIXTURES / "trading212-2024.csv").read_bytes()

LISTINGS = {"IE00B3XXRP09": ["VUSA.L"], "US0378331005": ["AAPL"]}


def _search(query: str) -> list[str]:
    return LISTINGS.get(query, [])


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    """A user whose accounts keep one entry per trade."""

    def __init__(self, path: Path) -> None:
        database = Database(path)
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        with database.engine.begin() as connection:
            connection.execute(text("UPDATE users SET transaction_type = 'per_transaction'"))
        self.isa = AccountStore(path).create(self.alice, "My ISA", "ISA").id
        self.holdings = HoldingStore(path)
        self.imports = ImportStore(path)
        self.ledger = ImportRepository(database)

    def run(self, content: bytes) -> None:
        preview = self.imports.preview(self.alice, self.isa, "trading212", content, _search)
        self.imports.commit(self.alice, preview.import_id)

    def held(self) -> dict[str, tuple[float, float]]:
        return {
            h.ticker: (h.quantity, round(h.average_price, 6))
            for h in self.holdings.for_account(self.alice, self.isa)
        }

    def entries(self) -> list[tuple[str, str, str, float]]:
        """``(ticker, date, side, quantity)`` of each ledger entry, oldest first."""
        return sorted(
            (ticker, e.trade_date, e.side, e.quantity)
            for ticker, entries in self.ledger.ledger(self.isa).items()
            for e in entries
        )


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "ledger.db")


def test_each_trade_becomes_one_ledger_entry_keyed_by_its_order_id(world: World) -> None:
    world.run(Y2023)

    assert world.entries() == [
        ("AAPL", "2023-01-05", "BUY", 2.0),
        ("AAPL", "2023-04-12", "SELL", 1.0),
        ("VUSA.L", "2023-02-10", "BUY", 3.0),
    ]
    assert sorted(key for _, key in world.ledger.known_trades(world.isa)) == [
        "t212:EOF0001",
        "t212:EOF0002",
        "t212:EOF0003",
    ]
    assert world.held() == {"AAPL": (1.0, 130.0), "VUSA.L": (3.0, 68.2)}


def test_importing_the_same_export_again_adds_nothing(world: World) -> None:
    world.run(Y2023)
    before = world.entries()

    with pytest.raises(DuplicateImportError):
        world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    assert world.entries() == before


def test_an_overlapping_export_adds_only_the_new_trades(world: World) -> None:
    world.run(Y2023)

    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2024, _search)
    assert [t.dedup_key for t in preview.duplicates] == ["t212:EOF0002"]
    world.imports.commit(world.alice, preview.import_id)

    assert len(world.entries()) == 5
    assert world.held()["VUSA.L"][0] == 5.0


def test_the_order_exports_are_imported_in_does_not_change_the_position(tmp_path: Path) -> None:
    forward, backward = World(tmp_path / "a.db"), World(tmp_path / "b.db")
    for content in (Y2023, Y2024):
        forward.run(content)
    for content in (Y2024, Y2023):
        backward.run(content)

    # The position is rebuilt from the ledger by date, so even the average agrees.
    assert forward.held() == backward.held()
    assert forward.held()["AAPL"] == pytest.approx((5.0, 166.0))
    assert forward.entries() == backward.entries()


def test_a_sell_larger_than_the_ledger_holds_on_its_date_is_rejected(world: World) -> None:
    world.run(Y2024)
    sell = Y2023.decode().replace("Market sell,2023-04-12", "Market sell,2023-01-04")

    preview = world.imports.preview(world.alice, world.isa, "trading212", sell.encode(), _search)

    assert [
        (r.ticker, "held" in r.reason) for r in preview.invalid_rows if "sells" in r.reason
    ] == [("AAPL", True)]


def test_a_positions_file_is_refused_in_a_per_transaction_account(world: World) -> None:
    csv = b"ticker,no_of_shares,average_price\nAAPL,2,100\n"

    with pytest.raises(ValidationError, match="per transaction"):
        world.imports.preview(world.alice, world.isa, "average_price", csv)
    with pytest.raises(ValidationError, match="per transaction"):
        world.imports.preview(world.alice, world.isa, "auto", csv)
    assert world.held() == {}


def test_a_positions_preview_is_not_committed_after_switching_to_per_transaction(
    tmp_path: Path,
) -> None:
    world = World(tmp_path / "switch.db")
    with Database(tmp_path / "switch.db").engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = 'average_cost'"))
    csv = b"ticker,no_of_shares,average_price\nAAPL,2,100\n"
    preview = world.imports.preview(world.alice, world.isa, "average_price", csv)
    with Database(tmp_path / "switch.db").engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = 'per_transaction'"))

    with pytest.raises(ValidationError, match="per transaction"):
        world.imports.commit(world.alice, preview.import_id)

    assert world.held() == {}


def test_a_trades_file_says_it_is_folded_only_in_an_average_cost_account(tmp_path: Path) -> None:
    world = World(tmp_path / "notes.db")
    per_transaction = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)
    with Database(tmp_path / "notes.db").engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = 'average_cost'"))
    average = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    assert per_transaction.notes == []
    assert [n.startswith("Your transaction type is average cost") for n in average.notes] == [True]
