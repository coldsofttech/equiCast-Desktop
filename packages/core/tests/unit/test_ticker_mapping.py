from pathlib import Path

import pytest

from equicast import UserStore
from equicast.errors import UnknownTickerMappingError, ValidationError
from equicast.security import passwords as password_module
from equicast.ticker_mapping import ImportInstrument, Search, TickerMapper, guess


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        self.mapper = TickerMapper(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "mappings.db")


def _one(
    world: World,
    ticker: str,
    isin: str | None,
    currency: str | None,
    search: Search | None = None,
) -> ImportInstrument:
    (found,) = world.mapper.resolve(world.alice, "trading212", [(ticker, isin, currency)], search)
    return found


@pytest.mark.parametrize(
    ("ticker", "isin", "currency", "expected"),
    [
        ("AAPL", "US0378331005", "USD", "AAPL"),
        ("VUSA", "IE00B3XXRP09", "GBp", "VUSA.L"),
        ("RR", None, "GBP", "RR.L"),
        ("SAP", "DE0007164600", "EUR", "SAP.DE"),
        ("AIR", "FR0000130007", "EUR", "AIR.PA"),
        ("BP.L", None, "GBp", "BP.L"),
        ("XYZ", "LU123", "EUR", None),
        ("XYZ", None, "CHF", None),
        ("XYZ", None, None, None),
    ],
)
def test_the_guess_follows_the_currency_and_the_isin_country(
    ticker: str, isin: str | None, currency: str | None, expected: str | None
) -> None:
    assert guess(ticker, isin, currency) == expected


def test_without_a_search_the_guess_is_used(world: World) -> None:
    found = _one(world, "VUSA", "IE00B3XXRP09", "GBp")

    assert (found.symbol, found.match, found.candidates) == ("VUSA.L", "ticker", [])


def test_an_unguessable_instrument_has_no_symbol(world: World) -> None:
    found = _one(world, "XYZ", None, "CHF")

    assert (found.symbol, found.match) == (None, "none")


def test_an_isin_match_beats_the_guess_and_the_listing_in_the_currency_comes_first(
    world: World,
) -> None:
    found = _one(
        world, "VUSA", "IE00B3XXRP09", "GBp", search=lambda _q: ["VUSA.AS", "VUSA.L", "VUSA.DE"]
    )

    assert (found.symbol, found.match) == ("VUSA.L", "isin")
    assert found.candidates == ["VUSA.L", "VUSA.AS", "VUSA.DE"]


def test_a_euro_listing_prefers_the_isin_countrys_exchange(world: World) -> None:
    found = _one(world, "SAP", "DE0007164600", "EUR", search=lambda _q: ["SAP", "SAP.F", "SAP.DE"])

    assert found.symbol == "SAP.DE"


def test_a_failing_or_empty_search_falls_back_to_the_guess(world: World) -> None:
    def broken(_query: str) -> list[str]:
        raise RuntimeError("offline")

    assert _one(world, "AAPL", "US0378331005", "USD", search=broken).match == "ticker"
    assert _one(world, "AAPL", "US0378331005", "USD", search=lambda _q: []).match == "ticker"


def test_a_saved_mapping_beats_the_isin_and_the_guess(world: World) -> None:
    world.mapper.save(
        world.alice,
        "trading212",
        [ImportInstrument("VUSA", "IE00B3XXRP09", "GBp", "VUSA.AS", "manual")],
    )

    found = _one(world, "vusa", "ie00b3xxrp09", "GBp", search=lambda _q: ["VUSA.L"])

    assert (found.symbol, found.match) == ("VUSA.AS", "saved")


def test_a_mapping_saved_for_a_ticker_with_a_new_isin_is_not_reused(world: World) -> None:
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("OLD", "US111", "USD", "OLD.X", "manual")]
    )

    changed = _one(world, "OLD", "US222", "USD")
    unchanged = _one(world, "OLD", "US111", "USD")

    assert (changed.symbol, changed.match) == ("OLD", "ticker")
    assert unchanged.symbol == "OLD.X"


def test_a_mapping_saved_without_an_isin_applies_to_a_row_with_one(world: World) -> None:
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("RR", None, "GBP", "RR.L", "manual")]
    )

    assert _one(world, "RR", "GB00B63H8491", "GBP").match == "saved"


def test_mappings_are_per_user_and_per_source(world: World) -> None:
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("AAA", None, None, "AAA.L", "manual")]
    )

    assert world.mapper.resolve(world.bob, "trading212", [("AAA", None, "USD")])[0].symbol == "AAA"
    assert (
        world.mapper.resolve(world.alice, "generic", [("AAA", None, None)], suggest=False)[0].symbol
        == "AAA"
    )


def test_a_generic_ticker_stands_for_itself_unless_mapped(world: World) -> None:
    (found,) = world.mapper.resolve(world.alice, "generic", [("MSFT", None, None)], suggest=False)

    assert (found.symbol, found.match) == ("MSFT", "ticker")


def test_the_same_instrument_twice_is_resolved_once(world: World) -> None:
    found = world.mapper.resolve(
        world.alice,
        "trading212",
        [("AAPL", "US1", "USD"), ("aapl", "us1", "USD"), ("MSFT", None, "USD")],
    )

    assert [i.source_ticker for i in found] == ["AAPL", "MSFT"]


def test_saving_again_updates_and_skips_instruments_with_no_symbol(world: World) -> None:
    world.mapper.save(
        world.alice,
        "trading212",
        [
            ImportInstrument("AAA", None, "GBP", "AAA.L", "ticker"),
            ImportInstrument("B", None, None, None, "none"),
        ],
    )
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("AAA", None, "GBP", "AAA.AS", "manual")]
    )

    (row,) = world.mapper.mappings(world.alice)

    assert (row.source_ticker, row.symbol, row.currency, row.source) == (
        "AAA",
        "AAA.AS",
        "GBP",
        "trading212",
    )


def test_mappings_are_searched_edited_and_deleted(world: World) -> None:
    world.mapper.save(
        world.alice,
        "trading212",
        [
            ImportInstrument("VUSA", "IE00B3XXRP09", "GBp", "VUSA.L", "ticker"),
            ImportInstrument("AAPL", "US0378331005", "USD", "AAPL", "ticker"),
        ],
    )

    assert [m.source_ticker for m in world.mapper.mappings(world.alice)] == ["AAPL", "VUSA"]
    assert [m.source_ticker for m in world.mapper.mappings(world.alice, "vus")] == ["VUSA"]
    assert [m.source_ticker for m in world.mapper.mappings(world.alice, "us0378")] == ["AAPL"]
    assert world.mapper.mappings(world.bob) == []

    vusa = world.mapper.mappings(world.alice, "vusa")[0]
    assert world.mapper.update(world.alice, vusa.id, " VUSA.AS ").symbol == "VUSA.AS"
    world.mapper.delete(world.alice, vusa.id)
    assert [m.source_ticker for m in world.mapper.mappings(world.alice)] == ["AAPL"]


def test_editing_or_deleting_another_users_mapping_is_refused(world: World) -> None:
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("AAA", None, None, "AAA.L", "ticker")]
    )
    (row,) = world.mapper.mappings(world.alice)

    with pytest.raises(UnknownTickerMappingError):
        world.mapper.update(world.bob, row.id, "X")
    with pytest.raises(UnknownTickerMappingError):
        world.mapper.delete(world.bob, row.id)
    with pytest.raises(UnknownTickerMappingError):
        world.mapper.delete(world.alice, 999)


@pytest.mark.parametrize("symbol", ["", "   ", "X" * 21])
def test_a_bad_symbol_is_refused(world: World, symbol: str) -> None:
    world.mapper.save(
        world.alice, "trading212", [ImportInstrument("AAA", None, None, "AAA.L", "ticker")]
    )
    (row,) = world.mapper.mappings(world.alice)

    with pytest.raises(ValidationError):
        world.mapper.update(world.alice, row.id, symbol)
