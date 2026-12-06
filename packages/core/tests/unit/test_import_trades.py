import io
from pathlib import Path
from typing import NamedTuple, cast

import pytest

from equicast import (
    AccountStore,
    DuplicateImportError,
    HoldingStore,
    ImportStore,
    UserStore,
)
from equicast.db import Database
from equicast.imports import (
    ImportParseError,
    InvalidRow,
    LedgerEntry,
    TradeRow,
    detect_source,
    parse_trades_csv,
    plan_trades,
)
from equicast.security import passwords as password_module

HEADER = "date,ticker,type,no_of_shares,price_native"


class Parsed(NamedTuple):
    rows: list[TradeRow]
    invalid_rows: list[InvalidRow]


def _parse(text: str) -> Parsed:
    result = parse_trades_csv(io.BytesIO(text.encode()))
    return Parsed(cast("list[TradeRow]", list(result.rows)), result.invalid_rows)


def test_parser_reads_trades_and_collects_bad_rows() -> None:
    result = _parse(
        f"{HEADER},currency,fx_rate,external_id\n"
        "2024-01-02,aapl,buy,2,100,GBX,0.8,t1\n"
        "2024-13-01,AAPL,BUY,1,1\n"
        "2024-01-03,AAPL,HOLD,1,1\n"
        "2024-01-04,AAPL,SELL,0,1\n"
    )

    [row] = result.rows
    assert (row.trade_date, row.ticker, row.side, row.currency, row.fx_rate) == (
        "2024-01-02",
        "aapl",
        "BUY",
        "GBp",
        0.8,
    )
    assert row.dedup_key == "id:t1"
    assert [r.row_number for r in result.invalid_rows] == [3, 4, 5]


def test_parser_needs_the_trade_columns() -> None:
    with pytest.raises(ImportParseError, match="date"):
        _parse("ticker,type,no_of_shares,price_native\n")


def test_the_same_trade_gets_the_same_key_without_an_external_id() -> None:
    first = _parse(f"{HEADER}\n2024-01-02,AAPL,BUY,2,100\n").rows[0]
    second = _parse(f"{HEADER}\n2024-01-02,aapl,BUY,2,100\n").rows[0]
    other = _parse(f"{HEADER}\n2024-01-02,AAPL,BUY,2,101\n").rows[0]

    assert first.dedup_key == second.dedup_key != other.dedup_key


def test_source_is_detected_from_the_header() -> None:
    assert detect_source(f"{HEADER}\n".encode()) == "trades"
    assert detect_source(b"ticker,no_of_shares,average_price\n") == "average_price"
    assert detect_source(b"") == "average_price"


def test_replay_is_chronological_and_rejects_an_oversell() -> None:
    rows = _parse(
        f"{HEADER}\n"
        "2024-03-01,AAPL,BUY,10,200\n"
        "2024-01-01,AAPL,BUY,10,100\n"
        "2024-02-01,AAPL,SELL,5,150\n"
        "2024-01-15,AAPL,SELL,50,150\n"
    ).rows

    plan = plan_trades(rows, {}, {}, [], derive=False)

    [position] = plan.positions
    assert position.quantity == 15
    assert position.average_price == pytest.approx(2500 / 15)
    assert [r.row_number for r in plan.rejected] == [5]
    assert "only 10 held" in plan.rejected[0].reason
    assert [t.trade_date for t in plan.trades] == ["2024-01-01", "2024-02-01", "2024-03-01"]


def test_average_mode_extends_what_is_held() -> None:
    rows = _parse(f"{HEADER}\n2024-01-01,AAPL,BUY,2,200\n").rows

    plan = plan_trades(rows, {"AAPL": (2, 100)}, {}, [], derive=False)

    assert (plan.positions[0].quantity, plan.positions[0].average_price) == (4, 150)
    assert plan.positions[0].existing
    assert plan.openings == []


def test_known_and_repeated_trades_are_duplicates() -> None:
    rows = _parse(
        f"{HEADER}\n2024-01-01,AAPL,BUY,2,100\n2024-01-01,AAPL,BUY,2,100\n2024-01-02,AAPL,BUY,1,1\n"
    ).rows
    known = [("AAPL", rows[2].dedup_key)]

    plan = plan_trades(rows, {}, {}, known, derive=False)

    assert [t.row_number for t in plan.trades] == [2]
    assert [t.row_number for t in plan.duplicates] == [3, 4]


def test_derived_mode_counts_a_holding_as_an_opening_balance() -> None:
    rows = _parse(f"{HEADER}\n2024-01-01,AAPL,BUY,2,200\n").rows

    plan = plan_trades(rows, {"AAPL": (2, 100)}, {}, [], derive=True)

    assert plan.openings == [("AAPL", 2, 100)]
    assert (plan.positions[0].quantity, plan.positions[0].average_price) == (4, 150)


def test_derived_mode_replays_a_new_older_trade_before_the_ledger() -> None:
    older = _parse(f"{HEADER}\n2024-01-01,AAPL,BUY,10,100\n").rows
    ledger = {"AAPL": [LedgerEntry("2024-02-01", "SELL", 8, 150)]}

    plan = plan_trades(older, {"AAPL": (0, 100)}, ledger, [], derive=True)

    assert plan.rejected == []
    assert plan.positions[0].quantity == 2


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        self.users = UserStore(path)
        self.alice = self.users.register("alice", "correct horse").id
        self.isa = AccountStore(path).create(self.alice, "My ISA", "ISA").id
        self.holdings = HoldingStore(path)
        self.imports = ImportStore(path)
        self.engine = Database(path).engine

    def held(self) -> dict[str, tuple[float, float]]:
        return {
            h.ticker: (h.quantity, h.average_price)
            for h in self.holdings.for_account(self.alice, self.isa)
        }


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "trades.db")


FILE_ONE = f"{HEADER},external_id\n2024-01-01,AAPL,BUY,10,100,a\n2024-02-01,AAPL,SELL,4,150,b\n"
FILE_TWO = f"{HEADER},external_id\n2024-02-01,AAPL,SELL,4,150,b\n2024-03-01,AAPL,BUY,4,200,c\n"


def test_trades_import_into_an_average_cost_account(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "auto", FILE_ONE.encode())

    assert preview.kind == "trades"
    assert world.held() == {}
    result = world.imports.commit(world.alice, preview.import_id)

    assert result.trades_added == 2
    assert world.held() == {"AAPL": (6, 100)}


def test_overlapping_files_import_cleanly(world: World) -> None:
    world.imports.commit(
        world.alice,
        world.imports.preview(world.alice, world.isa, "trades", FILE_ONE.encode()).import_id,
    )

    preview = world.imports.preview(world.alice, world.isa, "trades", FILE_TWO.encode())
    assert [t.dedup_key for t in preview.duplicates] == ["id:b"]
    result = world.imports.commit(world.alice, preview.import_id)

    assert (result.trades_added, result.duplicates_skipped) == (1, 1)
    held = world.held()
    assert list(held) == ["AAPL"]
    assert held["AAPL"][0] == 10
    assert held["AAPL"][1] == pytest.approx(140)


def test_the_same_trades_file_is_refused_twice(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trades", FILE_ONE.encode())
    world.imports.commit(world.alice, preview.import_id)

    with pytest.raises(DuplicateImportError):
        world.imports.preview(world.alice, world.isa, "trades", FILE_ONE.encode())


def test_per_transaction_account_records_an_opening_balance(world: World) -> None:
    from sqlalchemy import text

    with world.engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = 'per_transaction'"))
    world.holdings.add(world.alice, world.isa, "AAPL", quantity=5, average_price=50)

    preview = world.imports.preview(world.alice, world.isa, "trades", FILE_ONE.encode())
    world.imports.commit(world.alice, preview.import_id)

    held = world.held()
    assert list(held) == ["AAPL"]
    assert held["AAPL"][0] == 11
    assert held["AAPL"][1] == pytest.approx(1250 / 15)
    again = world.imports.preview(world.alice, world.isa, "trades", FILE_TWO.encode())
    assert [t.dedup_key for t in again.duplicates] == ["id:b"]
