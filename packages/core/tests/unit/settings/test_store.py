import dataclasses
from pathlib import Path

import pytest

from equicast.config import choices
from equicast.errors import UnknownUserError, ValidationError
from equicast.models import User
from equicast.models.settings import GeneralSettings, MarketSettings
from equicast.security import passwords as password_module
from equicast.settings import SettingsStore, store
from equicast.users import UserStore


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        self.users = users
        self.path = path
        self.settings = SettingsStore(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "settings.db")


CHANGED_GENERAL = GeneralSettings("USD", "per_transaction", "UK", "higher")
CHANGED_MARKET = MarketSettings("yahoo_finance", 7, "1Y", 15)


def test_the_store_is_exported_from_the_package() -> None:
    assert SettingsStore is store.SettingsStore


def test_a_new_user_has_the_default_preferences(world: World) -> None:
    user = world.users.authenticate("alice", "correct horse")
    assert (user.currency, user.transaction_type, user.tax_residency) == (
        "GBP",
        "average_cost",
        "UK",
    )
    assert (user.income_tax_band, user.news_days, user.default_period) == ("basic", 30, "MAX")
    assert (user.market_provider, user.live_refresh_minutes) == ("yahoo_finance", 5)


def test_update_returns_the_user_with_the_new_preferences(world: World) -> None:
    user = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    assert isinstance(user, User)
    assert (user.id, user.username) == (world.alice, "alice")
    assert (user.currency, user.transaction_type) == ("USD", "per_transaction")
    assert (user.tax_residency, user.income_tax_band) == ("UK", "higher")
    assert (user.market_provider, user.news_days) == ("yahoo_finance", 7)
    assert (user.default_period, user.live_refresh_minutes) == ("1Y", 15)


def test_the_changes_are_stored(world: World) -> None:
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    user = world.users.authenticate("alice", "correct horse")
    assert (user.currency, user.income_tax_band, user.news_days) == ("USD", "higher", 7)
    assert (user.default_period, user.live_refresh_minutes) == ("1Y", 15)


def test_the_changes_survive_a_new_store_on_the_same_file(world: World) -> None:
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    again = UserStore(world.path).authenticate("alice", "correct horse")
    assert again.currency == "USD"


def test_update_does_not_touch_the_profile(world: World) -> None:
    world.users.update_profile(world.alice, "alice", "Alice", "Smith", b"png", "image/png")
    user = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    assert (user.first_name, user.last_name) == ("Alice", "Smith")
    assert (user.picture, user.picture_type) == (b"png", "image/png")


def test_update_does_not_touch_the_password(world: World) -> None:
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    assert world.users.authenticate("alice", "correct horse").id == world.alice


def test_update_only_changes_that_user(world: World) -> None:
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    other = world.users.authenticate("bob", "correct horse")
    assert (other.currency, other.income_tax_band, other.news_days) == ("GBP", "basic", 30)


def test_update_can_be_repeated_and_back_to_the_defaults(world: World) -> None:
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    user = world.settings.update(world.alice, GeneralSettings(), MarketSettings())
    assert (user.currency, user.news_days, user.live_refresh_minutes) == ("GBP", 30, 5)


def test_update_with_the_same_values_is_fine(world: World) -> None:
    first = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    assert world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET) == first


@pytest.mark.parametrize(
    "general",
    [
        GeneralSettings(currency="JPY"),
        GeneralSettings(transaction_type="fifo"),
        GeneralSettings(tax_residency="US"),
        GeneralSettings(income_tax_band="super"),
    ],
)
def test_bad_general_settings_are_refused_and_nothing_changes(
    world: World, general: GeneralSettings
) -> None:
    with pytest.raises(ValidationError):
        world.settings.update(world.alice, general, CHANGED_MARKET)
    user = world.users.authenticate("alice", "correct horse")
    assert (user.news_days, user.live_refresh_minutes) == (30, 5)


@pytest.mark.parametrize(
    "market_settings",
    [
        MarketSettings(news_days=5),
        MarketSettings(market_provider="bloomberg"),
        MarketSettings(default_period="5D"),
        MarketSettings(live_refresh_minutes=0),
        MarketSettings(live_refresh_minutes=61),
    ],
)
def test_bad_market_settings_are_refused_and_nothing_changes(
    world: World, market_settings: MarketSettings
) -> None:
    with pytest.raises(ValidationError):
        world.settings.update(world.alice, CHANGED_GENERAL, market_settings)
    assert world.users.authenticate("alice", "correct horse").currency == "GBP"


def test_general_settings_are_checked_before_market_settings(world: World) -> None:
    with pytest.raises(ValidationError, match="currency"):
        world.settings.update(
            world.alice, GeneralSettings(currency="JPY"), MarketSettings(news_days=5)
        )


def test_validation_comes_before_the_user_check(world: World) -> None:
    with pytest.raises(ValidationError):
        world.settings.update(9999, GeneralSettings(currency="JPY"), MarketSettings())


def test_update_for_an_unknown_user(world: World) -> None:
    with pytest.raises(UnknownUserError, match="user not found"):
        world.settings.update(9999, CHANGED_GENERAL, CHANGED_MARKET)


def test_update_for_a_deleted_user(world: World) -> None:
    world.users.delete_account(world.bob, "correct horse")
    with pytest.raises(UnknownUserError):
        world.settings.update(world.bob, CHANGED_GENERAL, CHANGED_MARKET)


def test_the_returned_user_is_immutable(world: World) -> None:
    user = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    with pytest.raises(dataclasses.FrozenInstanceError):
        user.currency = "EUR"  # type: ignore[misc]


def test_the_store_creates_its_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "settings.db"
    SettingsStore(path)
    assert path.is_file()


def test_the_store_validates_with_the_two_validators(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(choices, "validate_general", lambda s: seen.append("general"))
    monkeypatch.setattr(choices, "validate_market", lambda s: seen.append("market"))
    world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)
    assert seen == ["general", "market"]


def _with_shares(world: World, quantity: float) -> int:
    from equicast.accounts import AccountStore
    from equicast.holdings import HoldingStore

    account = AccountStore(world.path).create(world.alice, "ISA", "ISA").id
    HoldingStore(world.path).add(world.alice, account, "AAPL", quantity=quantity, average_price=10)
    return account


def test_the_transaction_type_is_locked_while_an_account_holds_shares(world: World) -> None:
    _with_shares(world, 2)

    with pytest.raises(ValidationError, match="transaction type cannot be changed"):
        world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)

    assert world.users.authenticate("alice", "correct horse").transaction_type == "average_cost"


def test_other_settings_may_change_while_shares_are_held(world: World) -> None:
    _with_shares(world, 2)
    same_type = dataclasses.replace(CHANGED_GENERAL, transaction_type="average_cost")

    user = world.settings.update(world.alice, same_type, CHANGED_MARKET)

    assert (user.currency, user.transaction_type) == ("USD", "average_cost")


def test_the_transaction_type_is_locked_by_shares_held_in_a_pie(world: World) -> None:
    from equicast.pies import PieStore

    account = _with_shares(world, 4)
    pies = PieStore(world.path)
    pie = pies.add(world.alice, account, "Growth")
    pies.import_holding(world.alice, account, pie.id, "AAPL", 100)

    with pytest.raises(ValidationError, match="transaction type cannot be changed"):
        world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)


def test_the_transaction_type_changes_when_nothing_is_held(world: World) -> None:
    _with_shares(world, 0)

    user = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)

    assert user.transaction_type == "per_transaction"


def test_another_users_shares_do_not_lock_the_transaction_type(world: World) -> None:
    from equicast.accounts import AccountStore
    from equicast.holdings import HoldingStore

    account = AccountStore(world.path).create(world.bob, "ISA", "ISA").id
    HoldingStore(world.path).add(world.bob, account, "AAPL", quantity=3, average_price=10)

    user = world.settings.update(world.alice, CHANGED_GENERAL, CHANGED_MARKET)

    assert user.transaction_type == "per_transaction"
