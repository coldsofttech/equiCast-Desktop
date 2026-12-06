from pathlib import Path

import pytest

from equicast import (
    AccountStore,
    DuplicateImportError,
    HoldingStore,
    ImportStore,
    UserStore,
    ValidationError,
)
from equicast.security import passwords as password_module
from equicast.ticker_mapping import TickerMapper

FIXTURES = Path(__file__).parents[4] / "tests" / "fixtures" / "imports" / "trading212"
Y2023 = (FIXTURES / "trading212-2023.csv").read_bytes()
Y2024 = (FIXTURES / "trading212-2024.csv").read_bytes()

#: What the market knows each ISIN as, for the lookups a preview makes.
LISTINGS = {"IE00B3XXRP09": ["VUSA.AS", "VUSA.L"], "US0378331005": ["AAPL"]}


def _search(query: str) -> list[str]:
    return LISTINGS.get(query, [])


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    def __init__(self, path: Path) -> None:
        self.path = path
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.isa = AccountStore(path).create(self.alice, "My ISA", "ISA").id
        self.holdings = HoldingStore(path)
        self.imports = ImportStore(path)
        self.mapper = TickerMapper(path)

    def held(self) -> dict[str, tuple[float, float]]:
        return {
            h.ticker: (h.quantity, round(h.average_price, 6))
            for h in self.holdings.for_account(self.alice, self.isa)
        }


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "t212.db")


def test_the_preview_reads_trades_maps_tickers_and_reports_what_it_left_out(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "auto", Y2023, _search)

    assert (preview.source, preview.kind) == ("trading212", "trades")
    assert [(t.ticker, t.side) for t in preview.trades] == [
        ("AAPL", "BUY"),
        ("VUSA.L", "BUY"),
        ("AAPL", "SELL"),
    ]
    assert {i.source_ticker: (i.symbol, i.match, i.rows) for i in preview.instruments} == {
        "AAPL": ("AAPL", "isin", 2),
        "VUSA": ("VUSA.L", "isin", 1),
    }
    assert preview.skipped["Deposit"] == 1
    assert [(a.ticker, a.action) for a in preview.corporate_actions] == []
    assert [r.ticker for r in preview.invalid_rows] == ["TSLA"]
    assert world.held() == {}


def test_a_corporate_action_is_only_warned_about_for_an_instrument_in_the_file(
    world: World,
) -> None:
    csv = Y2023.decode() + (
        "Market buy,2023-05-03 09:00:00,US88160R1014,TSLA,Tesla,EOF0009,1,200,USD,1.25,,GBP,160,"
        "GBP,,,,,,\n"
    )

    preview = world.imports.preview(world.alice, world.isa, "trading212", csv.encode(), _search)

    assert [(a.ticker, a.action) for a in preview.corporate_actions] == [
        ("TSLA", "Stock split open")
    ]


def test_commit_replays_trades_by_date_into_an_average_cost_position(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    result = world.imports.commit(world.alice, preview.import_id)

    assert (result.trades_added, result.duplicates_skipped, result.unresolved) == (3, 0, [])
    # AAPL: bought 2 at 130, sold 1 at 160, so 1 share is held at the 130 average.
    assert world.held() == {"AAPL": (1.0, 130.0), "VUSA.L": (3.0, 68.2)}


def test_the_symbols_are_remembered_and_used_on_the_next_import(world: World) -> None:
    world.imports.commit(
        world.alice,
        world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search).import_id,
    )

    assert {m.source_ticker: m.symbol for m in world.mapper.mappings(world.alice)} == {
        "AAPL": "AAPL",
        "VUSA": "VUSA.L",
    }
    # With no lookup at all, the saved mappings still resolve every instrument.
    again = world.imports.preview(world.alice, world.isa, "trading212", Y2024)
    assert {i.source_ticker: (i.symbol, i.match) for i in again.instruments} == {
        "AAPL": ("AAPL", "saved"),
        "VUSA": ("VUSA.L", "saved"),
    }


def test_a_failed_mapping_save_rolls_the_whole_import_back(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast.db import ticker_mappings

    def fail(*args: object, **kwargs: object) -> None:
        raise RuntimeError("disk full")

    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)
    monkeypatch.setattr(ticker_mappings, "add_mappings", fail)

    with pytest.raises(RuntimeError):
        world.imports.commit(world.alice, preview.import_id)

    monkeypatch.undo()
    assert world.held() == {}
    assert world.mapper.mappings(world.alice) == []
    # Nothing was recorded, so the same preview can still be imported.
    assert world.imports.commit(world.alice, preview.import_id).trades_added == 3


def test_a_refused_duplicate_commit_saves_none_of_its_mappings(world: World) -> None:
    first = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)
    second = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)
    world.imports.commit(world.alice, first.import_id)

    with pytest.raises(DuplicateImportError):
        world.imports.commit(world.alice, second.import_id, mappings={"VUSA": "VUSA.AS"})

    assert {m.source_ticker: m.symbol for m in world.mapper.mappings(world.alice)} == {
        "AAPL": "AAPL",
        "VUSA": "VUSA.L",
    }


def test_overlapping_exports_do_not_count_a_trade_twice(world: World) -> None:
    for content in (Y2023, Y2024):
        preview = world.imports.preview(world.alice, world.isa, "trading212", content, _search)
        world.imports.commit(world.alice, preview.import_id)

    # EOF0002 is in both files. VUSA: 3 + 2. AAPL: (2 - 1) at 130, then 4 at 175.
    held = world.held()
    assert set(held) == {"AAPL", "VUSA.L"}
    assert held["AAPL"] == pytest.approx((5.0, 166.0))
    assert held["VUSA.L"] == pytest.approx((5.0, (3 * 68.2 + 2 * 72.0) / 5))


def test_the_order_files_are_imported_in_does_not_change_what_is_held(tmp_path: Path) -> None:
    forward, backward = World(tmp_path / "a.db"), World(tmp_path / "b.db")
    for world, order in ((forward, (Y2023, Y2024)), (backward, (Y2024, Y2023))):
        for content in order:
            preview = world.imports.preview(world.alice, world.isa, "trading212", content, _search)
            world.imports.commit(world.alice, preview.import_id)

    # The quantities agree. An average cost folds each file into what the account holds, so a
    # file imported later is not placed by date among earlier trades.
    assert {t: q for t, (q, _) in forward.held().items()} == {
        t: q for t, (q, _) in backward.held().items()
    }


def test_the_same_file_cannot_be_imported_twice(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)
    world.imports.commit(world.alice, preview.import_id)

    with pytest.raises(DuplicateImportError):
        world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)


def test_an_instrument_with_no_symbol_is_left_out_and_reported(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023)

    unresolved = [i.source_ticker for i in preview.instruments if i.symbol is None]
    assert unresolved == []  # a USD ticker and a GBX ticker both have a guess

    csv = Y2023.decode().replace(",GBX,", ",CHF,")
    preview = world.imports.preview(world.alice, world.isa, "trading212", csv.encode())
    assert [(i.source_ticker, i.symbol, i.match) for i in preview.instruments if not i.symbol] == [
        ("VUSA", None, "none")
    ]

    result = world.imports.commit(world.alice, preview.import_id)

    assert result.unresolved == ["VUSA"]
    assert set(world.held()) == {"AAPL"}
    assert {m.source_ticker for m in world.mapper.mappings(world.alice)} == {"AAPL"}


def test_a_symbol_chosen_in_review_is_used_and_remembered(world: World) -> None:
    csv = Y2023.decode().replace(",GBX,", ",CHF,")
    preview = world.imports.preview(world.alice, world.isa, "trading212", csv.encode())

    result = world.imports.commit(world.alice, preview.import_id, mappings={"vusa": "vusa.sw"})

    assert result.unresolved == []
    assert "VUSA.SW" in world.held()
    (saved,) = world.mapper.mappings(world.alice, "vusa")
    assert saved.symbol == "VUSA.SW"


def test_a_chosen_symbol_replaces_a_suggestion(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    world.imports.commit(world.alice, preview.import_id, mappings={"VUSA": "VUSA.AS"})

    assert "VUSA.AS" in world.held()
    assert "VUSA.L" not in world.held()


def test_only_the_chosen_instruments_are_imported_and_remembered(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    world.imports.commit(world.alice, preview.import_id, tickers=["VUSA.L"])

    assert set(world.held()) == {"VUSA.L"}
    assert {m.source_ticker for m in world.mapper.mappings(world.alice)} == {"VUSA"}


def test_a_mapping_for_a_ticker_not_in_the_file_or_an_empty_symbol_is_refused(world: World) -> None:
    preview = world.imports.preview(world.alice, world.isa, "trading212", Y2023, _search)

    with pytest.raises(ValidationError, match="not in the file"):
        world.imports.commit(world.alice, preview.import_id, mappings={"NOPE": "X"})
    with pytest.raises(ValidationError):
        world.imports.commit(world.alice, preview.import_id, mappings={"VUSA": " "})
    assert world.held() == {}


def test_a_generic_file_uses_a_saved_mapping_but_never_guesses(world: World) -> None:
    csv = b"date,ticker,type,no_of_shares,price_native\n2024-01-02,VOD,BUY,10,70\n"
    first = world.imports.preview(world.alice, world.isa, "trades", csv)
    assert [(i.symbol, i.match) for i in first.instruments] == [("VOD", "ticker")]

    world.imports.commit(world.alice, first.import_id, mappings={"VOD": "VOD.L"})

    later = b"date,ticker,type,no_of_shares,price_native\n2024-02-02,VOD,BUY,5,71\n"
    again = world.imports.preview(world.alice, world.isa, "trades", later)
    assert [(i.symbol, i.match) for i in again.instruments] == [("VOD.L", "saved")]
    assert [t.ticker for t in again.trades] == ["VOD.L"]


def test_a_generic_file_that_is_not_remapped_saves_nothing(world: World) -> None:
    csv = b"ticker,no_of_shares,average_price\nAAPL,2,100\n"

    world.imports.commit(
        world.alice, world.imports.preview(world.alice, world.isa, "average_price", csv).import_id
    )

    assert world.mapper.mappings(world.alice) == []


def _unmatched(world: World) -> tuple[str, bytes]:
    csv = Y2023.decode().replace(",GBX,", ",CHF,").encode()
    return world.imports.preview(world.alice, world.isa, "trading212", csv).import_id, csv


def test_remap_works_the_preview_out_again_with_the_chosen_symbols(world: World) -> None:
    import_id, _ = _unmatched(world)

    again = world.imports.remap(world.alice, import_id, {"vusa": "vusa.sw"})

    assert again.import_id == import_id
    assert {i.source_ticker: (i.symbol, i.match) for i in again.instruments} == {
        "AAPL": ("AAPL", "ticker"),
        "VUSA": ("VUSA.SW", "manual"),
    }
    assert [t.ticker for t in again.trades] == ["AAPL", "VUSA.SW", "AAPL"]
    assert {p.ticker for p in again.positions} == {"AAPL", "VUSA.SW"}
    assert world.held() == {}
    assert world.mapper.mappings(world.alice) == []


def test_remap_starts_from_the_suggestions_each_time_and_then_commit_agrees(
    world: World,
) -> None:
    import_id, _ = _unmatched(world)
    world.imports.remap(world.alice, import_id, {"VUSA": "VUSA.SW"})

    back = world.imports.remap(world.alice, import_id, {})
    assert [i.symbol for i in back.instruments if i.source_ticker == "VUSA"] == [None]

    world.imports.remap(world.alice, import_id, {"VUSA": "VUSA.SW"})
    world.imports.commit(world.alice, import_id, mappings={"VUSA": "VUSA.SW"})
    assert set(world.held()) == {"AAPL", "VUSA.SW"}


def test_remap_refuses_an_unknown_import_another_user_or_a_bad_mapping(world: World) -> None:
    from equicast import UnknownImportError

    import_id, _ = _unmatched(world)
    bob = UserStore(world.path).register("bob", "correct horse").id

    with pytest.raises(UnknownImportError):
        world.imports.remap(world.alice, "nope", {})
    with pytest.raises(UnknownImportError):
        world.imports.remap(bob, import_id, {})
    with pytest.raises(ValidationError, match="not in the file"):
        world.imports.remap(world.alice, import_id, {"NOPE": "X"})
    with pytest.raises(ValidationError):
        world.imports.remap(world.alice, import_id, {"VUSA": " "})


def test_remap_keeps_what_the_preview_reported(world: World) -> None:
    import_id, csv = _unmatched(world)
    first = world.imports.preview(
        world.alice, world.isa, "trading212", csv.replace(b"2023-01-05", b"2023-01-06")
    )

    again = world.imports.remap(world.alice, first.import_id, {})

    assert again.skipped == first.skipped
    assert [r.row_number for r in again.invalid_rows] == [r.row_number for r in first.invalid_rows]
    assert import_id != first.import_id
