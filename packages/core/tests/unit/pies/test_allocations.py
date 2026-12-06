from pathlib import Path

import pytest

from equicast.accounts import AccountStore
from equicast.db import PieHoldingRow
from equicast.errors import (
    PieExistsError,
    PieHoldingInUseError,
    PieNotEmptyError,
    UnknownAccountError,
    UnknownHoldingError,
    UnknownPieError,
    ValidationError,
)
from equicast.holdings import HoldingStore
from equicast.pies import PieStore
from equicast.pies.mapping import holdings_from_rows
from equicast.pies.validation import validate_allocations
from equicast.security import passwords as password_module
from equicast.users import UserStore


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    """Two users, one account with one empty pie, sharing one database file."""

    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.user = users.register("alice", "correct horse").id
        self.other = users.register("bob", "correct horse").id
        self.accounts = AccountStore(path)
        self.account = self.accounts.create(self.user, "ISA", "ISA").id
        self.holdings = HoldingStore(path)
        self.pies = PieStore(path)
        self.pie = self.pies.add(self.user, self.account, "Tech").id

    def hold(self, ticker: str, quantity: float, price: float) -> None:
        self.holdings.add(self.user, self.account, ticker, quantity=quantity, average_price=price)

    def restock(self, ticker: str, quantity: float, price: float) -> None:
        from sqlalchemy import update

        from equicast.db.models import HoldingTable

        with self.holdings._holdings._database.session() as session:
            session.execute(
                update(HoldingTable)
                .where(HoldingTable.ticker == ticker)
                .values(quantity=quantity, average_price=price)
            )
            session.commit()

    def allocate(self, *pairs: tuple[str, float]) -> None:
        self.pies.replace_holdings(self.user, self.account, self.pie, pairs)

    def move_in(self, symbol: str, percent: float) -> None:
        self.pies.import_holding(self.user, self.account, self.pie, symbol, percent)

    def move_out(self, symbol: str, percent: float) -> None:
        self.pies.export_holding(self.user, self.account, self.pie, symbol, percent)

    def held(self, ticker: str) -> tuple[float, float]:
        items = self.holdings.for_account(self.user, self.account)
        item = next(h for h in items if h.ticker == ticker)
        return item.quantity, item.average_price

    def pie_rows(self) -> dict[str, tuple[float, float, float]]:
        rows = self.pies.holdings(self.user, self.account, self.pie)
        return {r.symbol: (r.target_pct, r.quantity, r.average_price) for r in rows}


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "pies.db")


# --- validate_allocations -----------------------------------------------------------------------


def test_an_empty_set_is_valid() -> None:
    assert validate_allocations([]) == []


def test_symbols_are_stripped_and_upper_cased() -> None:
    assert validate_allocations([(" aapl ", 60), ("msft", 40)]) == [("AAPL", 60), ("MSFT", 40)]


def test_thirds_to_two_decimals_total_100() -> None:
    result = validate_allocations([("A", 33.33), ("B", 33.33), ("C", 33.34)])
    assert [pct for _, pct in result] == [33.33, 33.33, 33.34]


@pytest.mark.parametrize("pct", [0, -1, 100.01, float("nan"), float("inf")])
def test_an_allocation_out_of_range_is_refused(pct: float) -> None:
    with pytest.raises(ValidationError, match="above 0 and at most 100"):
        validate_allocations([("A", pct)])


def test_more_than_two_decimals_is_refused() -> None:
    with pytest.raises(ValidationError, match="at most 2 decimals"):
        validate_allocations([("A", 50.001), ("B", 49.999)])


@pytest.mark.parametrize("symbol", ["", "   "])
def test_an_empty_symbol_is_refused(symbol: str) -> None:
    with pytest.raises(ValidationError, match="symbol must not be empty"):
        validate_allocations([(symbol, 100)])


def test_a_repeated_symbol_is_refused_whatever_its_case() -> None:
    with pytest.raises(ValidationError, match="AAPL is in the pie more than once"):
        validate_allocations([("AAPL", 50), (" aapl", 50)])


@pytest.mark.parametrize("pairs", [[("A", 99.99)], [("A", 60), ("B", 40.01)], [("A", 50)]])
def test_a_total_other_than_100_is_refused(pairs: list[tuple[str, float]]) -> None:
    with pytest.raises(ValidationError, match="total exactly 100%"):
        validate_allocations(pairs)


def test_a_single_holding_may_take_all_of_the_pie() -> None:
    assert validate_allocations([("A", 100)]) == [("A", 100)]


# --- holdings_from_rows -------------------------------------------------------------------------


def _row(symbol: str, target: float, quantity: float = 0.0, price: float = 0.0) -> PieHoldingRow:
    return PieHoldingRow(1, 1, symbol, quantity, price, target)


def test_weights_and_drift_come_from_value_over_total() -> None:
    rows = [_row("A", 50, 1, 10), _row("B", 50, 3, 10)]
    result = holdings_from_rows(rows, lambda _: 10.0)
    assert [(h.value, h.actual_pct, h.drift_pct) for h in result] == [
        (10.0, 25.0, -25.0),
        (30.0, 75.0, 25.0),
    ]


def test_a_holding_without_quantity_needs_no_price() -> None:
    asked: list[str] = []

    def price_of(symbol: str) -> float | None:
        asked.append(symbol)
        return 10.0

    result = holdings_from_rows([_row("A", 50, 2), _row("B", 50)], price_of)
    assert asked == ["A"]
    assert (result[1].value, result[1].actual_pct, result[1].drift_pct) == (0.0, 0.0, -50.0)


def test_an_unknown_price_leaves_value_weight_and_drift_empty() -> None:
    rows = [_row("A", 50, 1), _row("B", 50, 1)]
    result = holdings_from_rows(rows, lambda s: 10.0 if s == "A" else None)
    assert (result[0].actual_pct, result[0].drift_pct) == (100.0, 50.0)
    unknown = result[1]
    assert (unknown.price, unknown.value, unknown.actual_pct, unknown.drift_pct) == (
        None,
        None,
        None,
        None,
    )


def test_without_a_price_source_a_held_symbol_has_no_value() -> None:
    assert holdings_from_rows([_row("A", 100, 1)], None)[0].value is None


def test_a_pie_worth_nothing_has_zero_weights() -> None:
    result = holdings_from_rows([_row("A", 100)], lambda _: 10.0)
    assert (result[0].actual_pct, result[0].drift_pct) == (0.0, -100.0)


# --- replace_holdings and holdings --------------------------------------------------------------


def test_a_new_pie_has_no_holdings(world: World) -> None:
    assert world.pies.holdings(world.user, world.account, world.pie) == []


def test_replace_stores_the_set_with_zero_quantity(world: World) -> None:
    result = world.pies.replace_holdings(
        world.user, world.account, world.pie, [("aapl", 60), ("MSFT", 40.0)]
    )
    assert [(h.symbol, h.target_pct, h.quantity) for h in result] == [
        ("AAPL", 60, 0.0),
        ("MSFT", 40, 0.0),
    ]
    assert world.pie_rows() == {"AAPL": (60, 0, 0), "MSFT": (40, 0, 0)}


def test_replace_changes_targets_and_keeps_quantity(world: World) -> None:
    world.hold("AAPL", 4, 10)
    world.allocate(("AAPL", 50), ("MSFT", 50))
    world.move_in("AAPL", 100)
    world.allocate(("AAPL", 70), ("MSFT", 30))
    assert world.pie_rows() == {"AAPL": (70, 4, 10), "MSFT": (30, 0, 0)}


def test_replace_with_an_empty_set_empties_the_pie(world: World) -> None:
    world.allocate(("AAPL", 100))
    assert world.pies.replace_holdings(world.user, world.account, world.pie, []) == []
    assert world.pie_rows() == {}


def test_an_invalid_set_stores_nothing(world: World) -> None:
    world.allocate(("AAPL", 100))
    with pytest.raises(ValidationError):
        world.allocate(("MSFT", 60))
    assert world.pie_rows() == {"AAPL": (100, 0, 0)}


def test_leaving_out_a_symbol_with_quantity_is_refused_and_nothing_changes(world: World) -> None:
    world.hold("AAPL", 4, 10)
    world.allocate(("AAPL", 50), ("MSFT", 50))
    world.move_in("AAPL", 100)
    with pytest.raises(PieHoldingInUseError):
        world.allocate(("MSFT", 100))
    assert world.pie_rows() == {"AAPL": (50, 4, 10), "MSFT": (50, 0, 0)}


def test_a_symbol_without_quantity_can_be_left_out(world: World) -> None:
    world.allocate(("AAPL", 50), ("MSFT", 50))
    world.allocate(("MSFT", 100))
    assert list(world.pie_rows()) == ["MSFT"]


def test_holdings_use_the_price_source(world: World) -> None:
    world.hold("AAPL", 2, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 100)
    (held,) = world.pies.holdings(world.user, world.account, world.pie, lambda _: 25.0)
    assert (held.price, held.value, held.actual_pct, held.drift_pct) == (25.0, 50.0, 100.0, 0.0)


def test_another_users_account_is_unknown(world: World) -> None:
    pies, ids = world.pies, (world.other, world.account, world.pie)
    for call in (
        lambda: pies.holdings(*ids),
        lambda: pies.replace_holdings(*ids, []),
        lambda: pies.delete(*ids),
        lambda: pies.get(*ids),
        lambda: pies.update(*ids, "New"),
        lambda: pies.import_holding(*ids, "AAPL", 100),
    ):
        with pytest.raises(UnknownAccountError):
            call()


def test_an_unknown_pie_is_refused(world: World) -> None:
    pies, ids = world.pies, (world.user, world.account, 9999)
    for call in (
        lambda: pies.holdings(*ids),
        lambda: pies.replace_holdings(*ids, []),
        lambda: pies.delete(*ids),
        lambda: pies.get(*ids),
        lambda: pies.update(*ids, "New"),
        lambda: pies.import_holding(*ids, "AAPL", 100),
        lambda: pies.export_holding(*ids, "AAPL", 100),
    ):
        with pytest.raises(UnknownPieError, match="pie not found"):
            call()


# --- get, update and delete ---------------------------------------------------------------------


def test_get_returns_the_pie(world: World) -> None:
    assert world.pies.get(world.user, world.account, world.pie).name == "Tech"


def test_update_changes_the_details(world: World) -> None:
    pie = world.pies.update(world.user, world.account, world.pie, " Energy ", "d", "bolt")
    assert (pie.name, pie.description, pie.icon) == ("Energy", "d", "bolt")
    assert world.pies.get(world.user, world.account, world.pie) == pie


def test_update_validates(world: World) -> None:
    with pytest.raises(ValidationError):
        world.pies.update(world.user, world.account, world.pie, " ")


def test_update_refuses_another_pies_name_but_allows_its_own(world: World) -> None:
    world.pies.add(world.user, world.account, "Energy")
    with pytest.raises(PieExistsError):
        world.pies.update(world.user, world.account, world.pie, "energy")
    assert world.pies.update(world.user, world.account, world.pie, "TECH").name == "TECH"


def test_delete_removes_the_pie_and_its_allocations(world: World) -> None:
    world.allocate(("AAPL", 100))
    world.pies.delete(world.user, world.account, world.pie)
    assert world.pies.for_account(world.user, world.account) == []
    assert world.pies._pies.holdings(world.pie) == []


def test_delete_is_refused_while_a_quantity_remains(world: World) -> None:
    world.hold("AAPL", 1, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 100)
    with pytest.raises(PieNotEmptyError, match="export it before deleting"):
        world.pies.delete(world.user, world.account, world.pie)
    assert len(world.pies.for_account(world.user, world.account)) == 1


def test_delete_works_after_everything_is_exported(world: World) -> None:
    world.hold("AAPL", 1, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 100)
    world.move_out("AAPL", 100)
    world.pies.delete(world.user, world.account, world.pie)
    assert world.pies.for_account(world.user, world.account) == []


def test_deleting_an_account_removes_its_pie_holdings(world: World) -> None:
    world.allocate(("AAPL", 100))
    world.accounts.delete(world.user, world.account)
    assert world.pies._pies.holdings(world.pie) == []


# --- import and export --------------------------------------------------------------------------


def test_importing_all_moves_quantity_and_adds_a_new_symbol_at_zero(world: World) -> None:
    world.hold("AAPL", 4, 10)
    result = world.pies.import_holding(world.user, world.account, world.pie, "aapl", 100)
    assert [(h.symbol, h.target_pct, h.quantity, h.average_price) for h in result] == [
        ("AAPL", 0.0, 4.0, 10.0)
    ]
    assert world.held("AAPL") == (0.0, 10.0)


def test_a_partial_import_moves_a_share_and_leaves_the_rest(world: World) -> None:
    world.hold("AAPL", 4, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 25)
    assert world.held("AAPL") == (3.0, 10.0)
    assert world.pie_rows() == {"AAPL": (100, 1, 10)}


def test_a_move_leaves_targets_alone(world: World) -> None:
    world.hold("AAPL", 4, 10)
    world.allocate(("AAPL", 60), ("MSFT", 40))
    world.move_in("AAPL", 50)
    world.move_out("AAPL", 100)
    assert world.pie_rows()["AAPL"][0] == 60


def test_importing_more_averages_the_price(world: World) -> None:
    world.hold("AAPL", 2, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 100)
    world.restock("AAPL", 2, 30)
    world.move_in("AAPL", 100)
    assert world.pie_rows()["AAPL"][1:] == (4, 20)


def test_a_full_export_keeps_the_row_and_its_target(world: World) -> None:
    world.hold("AAPL", 4, 10)
    world.allocate(("AAPL", 100))
    world.move_in("AAPL", 100)
    world.move_out("AAPL", 100)
    assert world.pie_rows() == {"AAPL": (100, 0, 10)}
    assert world.held("AAPL") == (4.0, 10.0)


def test_a_move_of_an_unheld_symbol_is_refused(world: World) -> None:
    with pytest.raises(UnknownHoldingError, match="not held in the account"):
        world.move_in("AAPL", 100)
    with pytest.raises(UnknownHoldingError, match="not held in the pie"):
        world.move_out("AAPL", 100)


def test_moving_nothing_is_refused(world: World) -> None:
    world.hold("AAPL", 0, 10)
    with pytest.raises(ValidationError, match="no AAPL quantity to move"):
        world.move_in("AAPL", 100)


@pytest.mark.parametrize("percent", [0, -5, 100.5, float("nan"), float("inf")])
def test_a_percentage_out_of_range_is_refused(world: World, percent: float) -> None:
    with pytest.raises(ValidationError, match="above 0 and at most 100"):
        world.move_in("AAPL", percent)


def test_a_percentage_with_nine_decimals_is_refused(world: World) -> None:
    with pytest.raises(ValidationError, match="at most 8 decimals"):
        world.move_out("AAPL", 33.333333333)


def test_an_empty_symbol_to_move_is_refused(world: World) -> None:
    with pytest.raises(ValidationError, match="symbol must not be empty"):
        world.move_in(" ", 50)
