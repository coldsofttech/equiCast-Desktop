from pathlib import Path

import pytest

from equicast import (
    AccountStore,
    DuplicateImportError,
    HoldingStore,
    ImportStore,
    UnknownAccountError,
    UnknownImportError,
    UserStore,
    ValidationError,
)
from equicast.security import passwords as password_module

CSV = b"ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\nbad,x,1\n"


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        self.path = path
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        accounts = AccountStore(path)
        self.isa = accounts.create(self.alice, "My ISA", "ISA").id
        self.gia = accounts.create(self.alice, "My GIA", "GIA").id
        self.holdings = HoldingStore(path)
        self.imports = ImportStore(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "imports.db")


def _held(world: World, account: int) -> dict[str, tuple[float, float]]:
    return {
        h.ticker: (h.quantity, h.average_price)
        for h in world.holdings.for_account(world.alice, account)
    }


def test_preview_writes_nothing_and_reports_bad_rows(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    assert [p.ticker for p in preview.positions] == ["AAPL", "MSFT"]
    assert [r.row_number for r in preview.invalid_rows] == [4]
    assert _held(world, world.isa) == {}


def test_commit_creates_and_extends_positions(world: World) -> None:
    world.holdings.add(world.alice, world.isa, "aapl", quantity=2, average_price=200)
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    planned = world.imports.commit(world.alice, preview.import_id).positions

    assert [p.ticker for p in planned] == ["AAPL", "MSFT"]
    assert _held(world, world.isa) == {"AAPL": (4, 150), "MSFT": (1, 50)}


def test_commit_can_take_only_chosen_tickers(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    world.imports.commit(world.alice, preview.import_id, ["msft"])

    assert _held(world, world.isa) == {"MSFT": (1, 50)}


def test_commit_refuses_a_ticker_not_in_the_file(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    with pytest.raises(ValidationError, match="TSLA"):
        world.imports.commit(world.alice, preview.import_id, ["TSLA"])
    assert _held(world, world.isa) == {}


def test_commit_uses_the_holding_as_it_is_now(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.holdings.add(world.alice, world.isa, "MSFT", quantity=1, average_price=150)

    world.imports.commit(world.alice, preview.import_id)

    assert _held(world, world.isa)["MSFT"] == (2, 100)


def test_a_file_cannot_be_imported_twice_into_an_account(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, preview.import_id)

    with pytest.raises(DuplicateImportError):
        world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.preview(world.alice, world.gia, "average_price", CSV)


def test_two_previews_of_one_file_commit_only_once(world: World) -> None:
    first = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    second = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, first.import_id)

    with pytest.raises(DuplicateImportError):
        world.imports.commit(world.alice, second.import_id)
    assert _held(world, world.isa)["AAPL"] == (2, 100)


def test_a_preview_commits_once_and_only_for_its_user(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    with pytest.raises(UnknownImportError):
        world.imports.commit(world.bob, preview.import_id)
    world.imports.commit(world.alice, preview.import_id)
    with pytest.raises(UnknownImportError):
        world.imports.commit(world.alice, preview.import_id)


def test_an_expired_preview_is_gone(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    preview = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    real = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: real + 16 * 60)

    with pytest.raises(UnknownImportError):
        world.imports.commit(world.alice, preview.import_id)


def test_preview_checks_source_account_and_size(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValidationError, match="source"):
        world.imports.preview(world.alice, world.isa, "nope", CSV)
    with pytest.raises(UnknownAccountError):
        world.imports.preview(world.bob, world.isa, "average_price", CSV)
    monkeypatch.setattr("equicast.imports.MAX_FILE_BYTES", 10)
    with pytest.raises(ValidationError, match="MB"):
        world.imports.preview(world.alice, world.isa, "average_price", CSV)
    monkeypatch.setattr("equicast.imports.MAX_FILE_BYTES", 10**6)
    monkeypatch.setattr("equicast.imports.MAX_ROWS", 2)
    with pytest.raises(ValidationError, match="rows"):
        world.imports.preview(world.alice, world.isa, "average_price", CSV)


def test_overlong_tickers_become_invalid_rows(world: World) -> None:
    csv = b"ticker,no_of_shares,average_price\n" + b"X" * 40 + b",1,1\nAAPL,1,1\n"

    preview = world.imports.preview(world.alice, world.isa, "average_price", csv)

    assert [p.ticker for p in preview.positions] == ["AAPL"]
    assert len(preview.invalid_rows) == 1


# --- a file imported in parts -------------------------------------------------------------------


def test_the_rest_of_a_partly_imported_file_can_be_imported_later(world: World) -> None:
    first = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, first.import_id, tickers=["MSFT"])

    again = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    assert [p.ticker for p in again.positions] == ["AAPL"]
    assert again.already_imported == ["MSFT"]
    world.imports.commit(world.alice, again.import_id)
    assert _held(world, world.isa) == {"MSFT": (1, 50), "AAPL": (2, 100)}


def test_a_file_whose_tickers_are_all_imported_is_refused(world: World) -> None:
    first = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, first.import_id, tickers=["MSFT"])
    rest = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, rest.import_id)

    with pytest.raises(DuplicateImportError, match="every ticker"):
        world.imports.preview(world.alice, world.isa, "average_price", CSV)


def test_a_ticker_cannot_be_imported_twice_from_two_open_previews(world: World) -> None:
    one = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    two = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, one.import_id, tickers=["MSFT"])

    with pytest.raises(DuplicateImportError):
        world.imports.commit(world.alice, two.import_id)

    assert _held(world, world.isa) == {"MSFT": (1, 50)}


def test_a_file_imported_before_tickers_were_recorded_stays_refused(world: World) -> None:
    from sqlalchemy import text

    from equicast.db import Database

    first = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, first.import_id, tickers=["MSFT"])
    with Database(world.path).engine.begin() as connection:
        connection.execute(text("DELETE FROM import_batch_tickers"))

    with pytest.raises(DuplicateImportError, match="already imported"):
        world.imports.preview(world.alice, world.isa, "average_price", CSV)


def test_a_trades_file_is_imported_in_parts_too(world: World) -> None:
    csv = (
        b"date,ticker,type,no_of_shares,price_native,external_id\n"
        b"2024-01-01,AAPL,BUY,10,100,a\n"
        b"2024-01-02,MSFT,BUY,5,50,b\n"
    )
    first = world.imports.preview(world.alice, world.isa, "trades", csv)
    world.imports.commit(world.alice, first.import_id, tickers=["AAPL"])

    again = world.imports.preview(world.alice, world.isa, "trades", csv)

    assert [t.ticker for t in again.trades] == ["MSFT"]
    assert again.already_imported == ["AAPL"]
    assert again.duplicates == []
    remapped = world.imports.remap(world.alice, again.import_id, {})
    assert remapped.already_imported == ["AAPL"]


def test_the_rows_of_an_ignored_ticker_are_not_counted_as_imported(world: World) -> None:
    first = world.imports.preview(world.alice, world.isa, "average_price", CSV)
    world.imports.commit(world.alice, first.import_id, tickers=["AAPL"])

    again = world.imports.preview(world.alice, world.isa, "average_price", CSV)

    assert [i.source_ticker for i in again.instruments] == ["MSFT"]


def test_a_foreign_trade_is_converted_at_the_rate_on_its_trade_date(world: World) -> None:
    csv = (
        b"date,ticker,type,no_of_shares,price_native,currency,external_id\n"
        b"2024-01-15,AAPL,BUY,10,100,USD,a\n"
        b"2024-02-15,MSFT,BUY,5,50,USD,b\n"
    )
    days: list[str] = []

    def rate_on(currency: str, default: str, day: str) -> float | None:
        days.append(day)
        return 0.8 if day == "2024-01-15" else None

    preview = world.imports.preview(
        world.alice, world.isa, "trades", csv, rate_on=rate_on
    )

    assert [(t.ticker, t.fx_rate, t.fx_rate_date) for t in preview.trades] == [
        ("AAPL", 0.8, "2024-01-15")
    ]
    assert "2024-01-15" in days
    assert [r.ticker for r in preview.invalid_rows] == ["MSFT"]
