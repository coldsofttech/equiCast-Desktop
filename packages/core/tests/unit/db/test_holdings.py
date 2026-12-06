import pytest

from equicast.db import Database, HoldingRepository, HoldingRow
from equicast.db import holdings as module
from equicast.db.models import HoldingTable
from equicast.errors import HoldingExistsError


@pytest.fixture
def repo(database: Database) -> HoldingRepository:
    return HoldingRepository(database)


def add(
    repo: HoldingRepository, account_id: int = 1, ticker: str = "AAPL", **fields: object
) -> HoldingRow:
    values: dict[str, object] = {
        "name": "",
        "exchange": "",
        "instrument_type": "",
        "website": "",
        "quantity": 0.0,
        "average_price": 0.0,
    }
    values.update(fields)
    return repo.add(account_id, ticker, **values)  # type: ignore[arg-type]


def test_a_row_is_a_named_tuple_with_these_fields() -> None:
    assert HoldingRow._fields == (
        "id",
        "account_id",
        "ticker",
        "name",
        "exchange",
        "instrument_type",
        "website",
        "quantity",
        "average_price",
        "currency",
    )


def test_add_returns_the_stored_row(repo: HoldingRepository) -> None:
    row = add(
        repo,
        name="Apple",
        exchange="NMS",
        instrument_type="Equity",
        website="https://a.example",
        quantity=2.5,
        average_price=100.25,
    )
    assert row == HoldingRow(
        row.id, 1, "AAPL", "Apple", "NMS", "Equity", "https://a.example", 2.5, 100.25
    )


def test_add_gives_each_row_a_new_id(repo: HoldingRepository) -> None:
    assert add(repo, ticker="A").id != add(repo, ticker="B").id


def test_add_refuses_a_duplicate_ticker_in_the_same_account(repo: HoldingRepository) -> None:
    add(repo)
    with pytest.raises(HoldingExistsError, match="already holds this ticker"):
        add(repo, quantity=5.0)


def test_the_table_treats_tickers_that_differ_in_case_as_different(
    repo: HoldingRepository,
) -> None:
    # The migrated column has no NOCASE collation (unlike the other name columns), so the
    # uniqueness of "AAPL" and "aapl" is kept by HoldingStore, which upper-cases tickers.
    add(repo, ticker="AAPL")
    assert add(repo, ticker="aapl").ticker == "aapl"
    assert len(repo.for_account(1)) == 2


def test_the_same_ticker_is_fine_in_another_account(repo: HoldingRepository) -> None:
    add(repo, account_id=1)
    assert add(repo, account_id=2).account_id == 2


def test_a_failed_add_leaves_the_repository_usable(repo: HoldingRepository) -> None:
    add(repo)
    with pytest.raises(HoldingExistsError):
        add(repo)
    add(repo, ticker="MSFT")
    assert len(repo.for_account(1)) == 2


def test_for_account_lists_oldest_first_and_only_that_account(repo: HoldingRepository) -> None:
    for ticker in ("ZZZ", "AAA", "MMM"):
        add(repo, ticker=ticker)
    add(repo, account_id=2, ticker="OTHER")
    assert [row.ticker for row in repo.for_account(1)] == ["ZZZ", "AAA", "MMM"]
    assert [row.ticker for row in repo.for_account(2)] == ["OTHER"]
    assert repo.for_account(3) == []


def test_numbers_keep_their_precision(repo: HoldingRepository) -> None:
    row = add(repo, quantity=0.123456789, average_price=1234.56789)
    assert (
        (repo.for_account(1)[0].quantity, repo.for_account(1)[0].average_price)
        == (
            row.quantity,
            row.average_price,
        )
        == (0.123456789, 1234.56789)
    )


def test_delete_for_account_removes_only_that_account(repo: HoldingRepository) -> None:
    add(repo, account_id=1, ticker="A")
    add(repo, account_id=1, ticker="B")
    keep = add(repo, account_id=2, ticker="A")
    repo.delete_for_account(1)
    assert repo.for_account(1) == []
    assert repo.for_account(2) == [keep]


def test_delete_for_an_account_without_holdings_is_fine(repo: HoldingRepository) -> None:
    repo.delete_for_account(99)


def test_a_removed_ticker_can_be_added_again(repo: HoldingRepository) -> None:
    add(repo)
    repo.delete_for_account(1)
    assert add(repo).ticker == "AAPL"


def test_the_row_helper_copies_a_table_object() -> None:
    table = HoldingTable(
        id=4,
        account_id=1,
        ticker="A",
        name="n",
        exchange="e",
        instrument_type="t",
        website="w",
        quantity=1.5,
        average_price=2.5,
        currency="USD",
    )
    assert module._row(table) == HoldingRow(4, 1, "A", "n", "e", "t", "w", 1.5, 2.5, "USD")
