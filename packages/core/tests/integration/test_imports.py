"""Importing the generic average-price and trades CSVs into an account, from file to holdings."""

from pathlib import Path

import pytest

from equicast import (
    AccountStore,
    DuplicateImportError,
    HoldingStore,
    ImportStore,
    UnknownImportError,
    UserStore,
    ValidationError,
)

FIXTURES = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "imports" / "generic"


class App:
    """A user with one account, and the stores that import into it."""

    def __init__(self, path: Path) -> None:
        user = UserStore(path).register("alice", "correct horse")
        self.user_id = user.id
        self.account_id = AccountStore(path).create(user.id, "My ISA", "ISA").id
        self.imports = ImportStore(path)
        self.holdings = HoldingStore(path)

    def held(self) -> dict[str, tuple[float, float]]:
        return {
            h.ticker: (h.quantity, h.average_price)
            for h in self.holdings.for_account(self.user_id, self.account_id)
        }


@pytest.fixture
def app(db_path: Path) -> App:
    return App(db_path)


def _assert_position(actual: tuple[float, float], quantity: float, average_price: float) -> None:
    assert actual[0] == quantity
    assert actual[1] == pytest.approx(average_price)


def _csv(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_an_average_price_file_is_previewed_without_writing(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    assert (preview.source, preview.kind) == ("average_price", "positions")
    assert [p.ticker for p in preview.positions] == ["AAPL", "MSFT", "VOD.L", "VWRL.L"]
    assert app.held() == {}


def test_repeated_tickers_are_combined_into_one_weighted_position(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "average_price", _csv("generic-average-price.csv")
    )

    aapl = next(p for p in preview.positions if p.ticker == "AAPL")
    assert aapl.quantity == 15
    assert aapl.average_price == pytest.approx((10 * 150.25 + 5 * 170.00) / 15)
    assert not aapl.existing


def test_unusable_average_price_rows_are_reported_with_their_row_number(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    assert [(row.row_number, row.ticker) for row in preview.invalid_rows] == [
        (7, "TSLA"),
        (8, "NVDA"),
        (9, None),
    ]
    assert "above 0" in preview.invalid_rows[0].reason
    assert "not a number" in preview.invalid_rows[1].reason
    assert "ticker is missing" in preview.invalid_rows[2].reason


def test_committing_an_average_price_file_creates_the_holdings(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    result = app.imports.commit(app.user_id, preview.import_id)

    assert len(result.positions) == 4
    held = app.held()
    assert set(held) == {"AAPL", "MSFT", "VOD.L", "VWRL.L"}
    _assert_position(held["AAPL"], 15, 156.8333333)
    _assert_position(held["VOD.L"], 500, 72.5)


def test_only_the_chosen_tickers_are_committed(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    app.imports.commit(app.user_id, preview.import_id, ["msft", "VWRL.L"])

    assert app.held() == {"MSFT": (5, 310.40), "VWRL.L": (25, 98.12)}


def test_a_ticker_not_in_the_file_cannot_be_chosen(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    with pytest.raises(ValidationError):
        app.imports.commit(app.user_id, preview.import_id, ["GOOG"])

    assert app.held() == {}


def test_the_same_file_cannot_be_imported_twice(app: App) -> None:
    content = _csv("generic-average-price.csv")
    preview = app.imports.preview(app.user_id, app.account_id, "auto", content)
    app.imports.commit(app.user_id, preview.import_id)

    with pytest.raises(DuplicateImportError):
        app.imports.preview(app.user_id, app.account_id, "auto", content)


def test_a_preview_can_be_committed_only_once(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )
    app.imports.commit(app.user_id, preview.import_id)

    with pytest.raises(UnknownImportError):
        app.imports.commit(app.user_id, preview.import_id)


def test_a_trades_file_is_replayed_into_positions(app: App) -> None:
    preview = app.imports.preview(app.user_id, app.account_id, "auto", _csv("generic-trades.csv"))

    assert (preview.source, preview.kind) == ("trades", "trades")
    assert len(preview.trades) == 6
    assert preview.duplicates == []
    positions = {p.ticker: (p.quantity, p.average_price) for p in preview.positions}
    _assert_position(positions["AAPL"], 9, 184.3666667)
    _assert_position(positions["VOD.L"], 600, 69.4)
    _assert_position(positions["MSFT"], 4, 405.0)


def test_gbx_trades_are_read_as_pence(app: App) -> None:
    preview = app.imports.preview(app.user_id, app.account_id, "auto", _csv("generic-trades.csv"))

    assert {t.currency for t in preview.trades if t.ticker == "VOD.L"} == {"GBp"}


def test_bad_trade_rows_are_reported_and_a_sell_beyond_the_holding_is_rejected(app: App) -> None:
    preview = app.imports.preview(app.user_id, app.account_id, "auto", _csv("generic-trades.csv"))

    reasons = {row.ticker: row.reason for row in preview.invalid_rows}
    assert reasons.keys() == {"MSFT", "TSLA", "NVDA"}
    assert "sells 10 but only 4 held on 2024-03-01" in reasons["MSFT"]
    assert "price_native 'x' is not a number" in reasons["TSLA"]
    assert "not YYYY-MM-DD" in reasons["NVDA"]


def test_committing_a_trades_file_records_the_valid_trades(app: App) -> None:
    preview = app.imports.preview(app.user_id, app.account_id, "auto", _csv("generic-trades.csv"))

    result = app.imports.commit(app.user_id, preview.import_id)

    assert (result.trades_added, result.duplicates_skipped) == (6, 0)
    assert [row.ticker for row in result.rejected] == ["MSFT"]
    held = app.held()
    _assert_position(held["AAPL"], 9, 184.3666667)
    _assert_position(held["VOD.L"], 600, 69.4)
    _assert_position(held["MSFT"], 4, 405.0)
    assert "TSLA" not in held
    assert "NVDA" not in held


def test_trades_already_recorded_are_shown_as_duplicates(app: App) -> None:
    first = app.imports.preview(app.user_id, app.account_id, "auto", _csv("generic-trades.csv"))
    app.imports.commit(app.user_id, first.import_id)
    changed = _csv("generic-trades.csv") + b"2024-06-03,AAPL,BUY,1,190.00,USD,0.79,,,t-010\n"

    second = app.imports.preview(app.user_id, app.account_id, "trades", changed)

    assert len(second.duplicates) == 6
    assert [(t.ticker, t.side) for t in second.trades] == [("AAPL", "BUY")]


def _pie(app: App, path: Path) -> int:
    from equicast.db import Database, PieRepository

    return PieRepository(Database(path)).add(app.account_id, "Core", "", None).id


def _pie_holdings(path: Path, pie_id: int) -> dict[str, tuple[float, float, float]]:
    from equicast.db import Database, PieRepository

    return {
        h.symbol: (h.quantity, h.average_price, h.target_pct)
        for h in PieRepository(Database(path)).holdings(pie_id)
    }


def test_a_symbol_imported_into_a_pie_starts_at_zero_and_leaves_the_account_alone(
    app: App, db_path: Path
) -> None:
    pie_id = _pie(app, db_path)
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    assert [pie for pie, _ in preview.pies] == [pie_id]
    app.imports.commit(app.user_id, preview.import_id, destinations={"aapl": pie_id})

    assert "AAPL" not in app.held()
    assert "MSFT" in app.held()
    quantity, _, target = _pie_holdings(db_path, pie_id)["AAPL"]
    assert (quantity, target) == (15, 0)


def test_a_destination_must_be_a_pie_of_the_account(app: App) -> None:
    preview = app.imports.preview(
        app.user_id, app.account_id, "auto", _csv("generic-average-price.csv")
    )

    with pytest.raises(ValidationError):
        app.imports.remap(app.user_id, preview.import_id, {}, {"AAPL": 999})
