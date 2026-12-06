import dataclasses
import math
from pathlib import Path

import pytest

from equicast import holdings
from equicast.accounts import AccountStore
from equicast.config import catalog
from equicast.errors import (
    HoldingExistsError,
    UnknownAccountError,
    UnknownHoldingError,
    ValidationError,
)
from equicast.holdings import HoldingStore, _holding, _validate
from equicast.models import Holding
from equicast.security import passwords as password_module
from equicast.users import UserStore

_LIMITS = catalog.section("holding_limits", catalog.HOLDINGS)
MAX_TICKER_LENGTH = _LIMITS["ticker"]
MAX_TEXT_LENGTH = _LIMITS["text"]


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    """Two users, each with an account, sharing one database file."""

    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        accounts = AccountStore(path)
        self.alice_isa = accounts.create(self.alice, "My ISA", "ISA").id
        self.alice_gia = accounts.create(self.alice, "My GIA", "GIA").id
        self.bob_isa = accounts.create(self.bob, "Bob ISA", "ISA").id
        self.path = path
        self.accounts = accounts
        self.holdings = HoldingStore(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "holdings.db")


NO_TEXTS: tuple[tuple[str, str], ...] = ()


# --- configuration ------------------------------------------------------------------------------


def test_limits_come_from_the_configuration() -> None:
    assert (MAX_TICKER_LENGTH, MAX_TEXT_LENGTH) == (20, 253)


# --- _holding -----------------------------------------------------------------------------------


def test_holding_copies_a_row(world: World) -> None:
    created = world.holdings.add(
        world.alice,
        world.alice_isa,
        "VWRL",
        "Vanguard",
        "LSE",
        "ETF",
        "https://v.example",
        3.5,
        99.0,
    )
    row = world.holdings._holdings.for_account(world.alice_isa)[0]
    assert _holding(row) == created
    assert created == Holding(
        created.id,
        world.alice_isa,
        "VWRL",
        "Vanguard",
        "LSE",
        "ETF",
        "https://v.example",
        3.5,
        99.0,
    )


# --- _validate ----------------------------------------------------------------------------------


def test_validate_upper_cases_and_strips_the_ticker() -> None:
    assert _validate("  vwrl.l ", NO_TEXTS, 1.0, 1.0) == "VWRL.L"


@pytest.mark.parametrize("ticker", ["", "   ", "\t"])
def test_validate_refuses_an_empty_ticker(ticker: str) -> None:
    with pytest.raises(ValidationError, match="ticker must not be empty"):
        _validate(ticker, NO_TEXTS, 0.0, 0.0)


def test_validate_refuses_a_long_ticker_but_not_one_of_the_limit() -> None:
    assert _validate("T" * MAX_TICKER_LENGTH, NO_TEXTS, 0.0, 0.0) == "T" * MAX_TICKER_LENGTH
    with pytest.raises(ValidationError, match="ticker must be at most 20 characters"):
        _validate("T" * (MAX_TICKER_LENGTH + 1), NO_TEXTS, 0.0, 0.0)


def test_validate_counts_the_stripped_ticker() -> None:
    assert _validate(" " + "t" * MAX_TICKER_LENGTH + " ", NO_TEXTS, 0.0, 0.0)


def test_validate_refuses_a_long_text_and_names_it() -> None:
    texts = (("name", "n"), ("website", "w" * (MAX_TEXT_LENGTH + 1)))
    with pytest.raises(ValidationError, match="website must be at most 253 characters"):
        _validate("AAPL", texts, 0.0, 0.0)


def test_validate_accepts_texts_of_exactly_the_limit() -> None:
    _validate("AAPL", (("name", "n" * MAX_TEXT_LENGTH),), 0.0, 0.0)


@pytest.mark.parametrize("quantity", [-0.0001, -1.0, math.inf, -math.inf, math.nan])
def test_validate_refuses_a_bad_quantity(quantity: float) -> None:
    with pytest.raises(ValidationError, match="quantity must not be negative"):
        _validate("AAPL", NO_TEXTS, quantity, 1.0)


@pytest.mark.parametrize("price", [-0.01, -5.0, math.inf, -math.inf, math.nan])
def test_validate_refuses_a_bad_average_price(price: float) -> None:
    with pytest.raises(ValidationError, match="average price must not be negative"):
        _validate("AAPL", NO_TEXTS, 1.0, price)


@pytest.mark.parametrize(("quantity", "price"), [(0.0, 0.0), (0.000001, 0.01), (1e12, 1e6)])
def test_validate_accepts_zero_and_large_numbers(quantity: float, price: float) -> None:
    assert _validate("AAPL", NO_TEXTS, quantity, price) == "AAPL"


def test_validate_checks_in_order() -> None:
    with pytest.raises(ValidationError, match="ticker must not be empty"):
        _validate("", (("name", "x" * 999),), -1.0, -1.0)
    with pytest.raises(ValidationError, match="name must be at most"):
        _validate("AAPL", (("name", "x" * 999),), -1.0, -1.0)
    with pytest.raises(ValidationError, match="quantity"):
        _validate("AAPL", NO_TEXTS, -1.0, -1.0)


# --- add ----------------------------------------------------------------------------------------


def test_add_returns_the_new_holding(world: World) -> None:
    holding = world.holdings.add(
        world.alice,
        world.alice_isa,
        "vwrl",
        "Vanguard FTSE All-World",
        "LSE",
        "ETF",
        "https://vanguard.example",
        10.5,
        95.25,
    )
    assert holding == Holding(
        holding.id,
        world.alice_isa,
        "VWRL",
        "Vanguard FTSE All-World",
        "LSE",
        "ETF",
        "https://vanguard.example",
        10.5,
        95.25,
    )
    assert isinstance(holding.id, int)


def test_add_defaults(world: World) -> None:
    holding = world.holdings.add(world.alice, world.alice_isa, "AAPL")
    assert (holding.name, holding.exchange, holding.instrument_type, holding.website) == ("",) * 4
    assert (holding.quantity, holding.average_price) == (0.0, 0.0)


def test_add_strips_the_texts(world: World) -> None:
    holding = world.holdings.add(
        world.alice, world.alice_isa, "AAPL", " Apple ", " NMS ", " Equity ", " https://a.example "
    )
    assert (holding.name, holding.exchange, holding.instrument_type, holding.website) == (
        "Apple",
        "NMS",
        "Equity",
        "https://a.example",
    )


def test_add_counts_the_stripped_text_length(world: World) -> None:
    name = " " + "n" * MAX_TEXT_LENGTH + " "
    assert world.holdings.add(world.alice, world.alice_isa, "AAPL", name).name == "n" * 253


@pytest.mark.parametrize("field", ["name", "exchange", "instrument_type", "website"])
def test_add_refuses_each_long_text(world: World, field: str) -> None:
    label = field.replace("_", " ")
    with pytest.raises(ValidationError, match=f"{label} must be at most 253 characters"):
        world.holdings.add(world.alice, world.alice_isa, "AAPL", **{field: "x" * 254})  # type: ignore[arg-type]
    assert world.holdings.for_account(world.alice, world.alice_isa) == []


def test_add_refuses_an_empty_ticker(world: World) -> None:
    with pytest.raises(ValidationError, match="ticker must not be empty"):
        world.holdings.add(world.alice, world.alice_isa, "  ")


def test_add_refuses_negative_numbers(world: World) -> None:
    with pytest.raises(ValidationError, match="quantity"):
        world.holdings.add(world.alice, world.alice_isa, "AAPL", quantity=-1.0)
    with pytest.raises(ValidationError, match="average price"):
        world.holdings.add(world.alice, world.alice_isa, "AAPL", average_price=-1.0)
    assert world.holdings.for_account(world.alice, world.alice_isa) == []


def test_add_keeps_fractional_quantities_exactly(world: World) -> None:
    holding = world.holdings.add(
        world.alice, world.alice_isa, "AAPL", quantity=0.123456, average_price=1234.5678
    )
    assert (holding.quantity, holding.average_price) == (0.123456, 1234.5678)


def test_add_gives_each_holding_its_own_id(world: World) -> None:
    first = world.holdings.add(world.alice, world.alice_isa, "AAPL")
    second = world.holdings.add(world.alice, world.alice_isa, "MSFT")
    assert first.id != second.id


def test_add_refuses_a_duplicate_ticker_in_the_same_account(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL", quantity=1.0)
    with pytest.raises(HoldingExistsError, match="already holds this ticker"):
        world.holdings.add(world.alice, world.alice_isa, "AAPL", quantity=5.0)
    assert [h.quantity for h in world.holdings.for_account(world.alice, world.alice_isa)] == [1.0]


def test_a_duplicate_is_found_regardless_of_case_and_spaces(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    for ticker in ("aapl", "  AAPL ", "Aapl"):
        with pytest.raises(HoldingExistsError):
            world.holdings.add(world.alice, world.alice_isa, ticker)


def test_the_same_ticker_may_be_held_in_another_account(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    assert world.holdings.add(world.alice, world.alice_gia, "AAPL").account_id == world.alice_gia


def test_the_same_ticker_may_be_held_by_another_user(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    assert world.holdings.add(world.bob, world.bob_isa, "AAPL").account_id == world.bob_isa


def test_add_to_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError, match="account not found"):
        world.holdings.add(world.alice, 9999, "AAPL")


def test_add_to_another_users_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.holdings.add(world.alice, world.bob_isa, "AAPL")
    assert world.holdings.for_account(world.bob, world.bob_isa) == []


def test_add_for_an_unknown_user(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.holdings.add(9999, world.alice_isa, "AAPL")


def test_validation_comes_before_the_account_check(world: World) -> None:
    with pytest.raises(ValidationError):
        world.holdings.add(world.alice, 9999, "")


# --- for_account --------------------------------------------------------------------------------


def test_an_account_starts_without_holdings(world: World) -> None:
    assert world.holdings.for_account(world.alice, world.alice_isa) == []


def test_holdings_are_listed_oldest_first(world: World) -> None:
    for ticker in ("ZZZ", "AAA", "MMM"):
        world.holdings.add(world.alice, world.alice_isa, ticker)
    assert [h.ticker for h in world.holdings.for_account(world.alice, world.alice_isa)] == [
        "ZZZ",
        "AAA",
        "MMM",
    ]


def test_each_account_lists_only_its_own_holdings(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    world.holdings.add(world.alice, world.alice_gia, "MSFT")
    assert [h.ticker for h in world.holdings.for_account(world.alice, world.alice_isa)] == ["AAPL"]
    assert [h.ticker for h in world.holdings.for_account(world.alice, world.alice_gia)] == ["MSFT"]


def test_listed_holdings_equal_the_added_ones(world: World) -> None:
    added = world.holdings.add(world.alice, world.alice_isa, "AAPL", "Apple", quantity=2.0)
    assert world.holdings.for_account(world.alice, world.alice_isa) == [added]


def test_listing_returns_a_new_list_each_time(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    first = world.holdings.for_account(world.alice, world.alice_isa)
    first.clear()
    assert len(world.holdings.for_account(world.alice, world.alice_isa)) == 1


def test_for_account_with_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.holdings.for_account(world.alice, 9999)


def test_for_account_with_another_users_account(world: World) -> None:
    world.holdings.add(world.bob, world.bob_isa, "SECRET")
    with pytest.raises(UnknownAccountError):
        world.holdings.for_account(world.alice, world.bob_isa)


# --- persistence and cleanup --------------------------------------------------------------------


def test_holdings_are_kept_in_the_database_file(world: World) -> None:
    added = world.holdings.add(world.alice, world.alice_isa, "AAPL", "Apple", quantity=2.0)
    assert HoldingStore(world.path).for_account(world.alice, world.alice_isa) == [added]


def test_the_store_creates_its_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "holdings.db"
    HoldingStore(path)
    assert path.is_file()


def test_deleting_an_account_removes_its_holdings(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    world.holdings.add(world.alice, world.alice_gia, "MSFT")
    world.accounts.delete(world.alice, world.alice_isa)
    assert world.holdings._holdings.for_account(world.alice_isa) == []
    assert [h.ticker for h in world.holdings.for_account(world.alice, world.alice_gia)] == ["MSFT"]
    with pytest.raises(UnknownAccountError):
        world.holdings.for_account(world.alice, world.alice_isa)


def test_holdings_are_immutable(world: World) -> None:
    holding = world.holdings.add(world.alice, world.alice_isa, "AAPL")
    with pytest.raises(dataclasses.FrozenInstanceError):
        holding.quantity = 5.0  # type: ignore[misc]


def test_module_exposes_the_store() -> None:
    assert holdings.HoldingStore is HoldingStore


def test_removing_a_holding_leaves_the_others(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    world.holdings.add(world.alice, world.alice_isa, "MSFT")
    world.holdings.remove(world.alice, world.alice_isa, "aapl")
    assert [h.ticker for h in world.holdings.for_account(world.alice, world.alice_isa)] == ["MSFT"]


def test_removing_a_missing_holding_is_refused(world: World) -> None:
    with pytest.raises(UnknownHoldingError):
        world.holdings.remove(world.alice, world.alice_isa, "AAPL")


def test_removing_a_holding_needs_the_users_own_account(world: World) -> None:
    world.holdings.add(world.alice, world.alice_isa, "AAPL")
    with pytest.raises(UnknownAccountError):
        world.holdings.remove(world.bob, world.alice_isa, "AAPL")
