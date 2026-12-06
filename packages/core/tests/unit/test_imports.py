import io
from typing import NamedTuple, cast

import pytest

from equicast.imports import (
    PRESETS,
    AveragePriceRow,
    ImportParseError,
    InvalidRow,
    parse_average_price_csv,
    plan_average_positions,
)


class Parsed(NamedTuple):
    rows: list[AveragePriceRow]
    invalid_rows: list[InvalidRow]


def _parse(text: str | bytes) -> Parsed:
    result = parse_average_price_csv(
        io.BytesIO(text) if isinstance(text, bytes) else io.StringIO(text)
    )
    return Parsed(cast("list[AveragePriceRow]", list(result.rows)), result.invalid_rows)


def test_parses_rows_and_normalises_headers_and_currency() -> None:
    result = _parse(
        ' Ticker ,NO_OF_SHARES,Average_Price,Currency\nVOD.L,10,72.5,GBX\nAAPL,1.5,"1,200.10",USD\n'
    )

    assert [row.ticker for row in result.rows] == ["VOD.L", "AAPL"]
    assert result.rows[0].currency == "GBp"
    assert result.rows[1].average_price == 1200.10
    assert result.invalid_rows == []


def test_accepts_a_bom_and_skips_blank_lines() -> None:
    result = _parse(b"\xef\xbb\xbfticker,no_of_shares,average_price\n\nAAPL,2,100\n,,\n")

    assert [row.ticker for row in result.rows] == ["AAPL"]
    assert result.invalid_rows == []


def test_missing_columns_abort_the_parse() -> None:
    with pytest.raises(ImportParseError, match="no_of_shares"):
        _parse("ticker,average_price\nAAPL,1\n")


def test_non_utf8_aborts_the_parse() -> None:
    with pytest.raises(ImportParseError, match="UTF-8"):
        _parse(b"ticker,no_of_shares,average_price\n\xff\xfe,1,1\n")


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        (",1,1", "ticker is missing"),
        ("AAPL,,1", "no_of_shares is missing"),
        ("AAPL,abc,1", "not a number"),
        ("AAPL,0,1", "above 0"),
        ("AAPL,1,-5", "above 0"),
        ("AAPL,1,nan", "above 0"),
    ],
)
def test_bad_rows_are_collected_not_fatal(line: str, reason: str) -> None:
    result = _parse(f"ticker,no_of_shares,average_price\n{line}\nMSFT,1,2\n")

    assert [row.ticker for row in result.rows] == ["MSFT"]
    assert len(result.invalid_rows) == 1
    assert result.invalid_rows[0].row_number == 2
    assert reason in result.invalid_rows[0].reason


def _row(ticker: str, quantity: float, price: float) -> AveragePriceRow:
    return AveragePriceRow(2, ticker, quantity, price, None)


def test_plan_creates_a_new_position() -> None:
    [position] = plan_average_positions([_row("AAPL", 3, 100)], {})

    assert (position.quantity, position.average_price, position.existing) == (3, 100, False)


def test_plan_extends_a_held_position_at_a_weighted_average() -> None:
    [position] = plan_average_positions([_row("aapl", 3, 200)], {"AAPL": (2, 100)})

    assert position.existing
    assert position.quantity == 5
    assert position.average_price == pytest.approx(160)
    assert (position.add_quantity, position.add_average_price) == (3, 200)


def test_plan_combines_repeated_tickers_in_the_file() -> None:
    [position] = plan_average_positions([_row("AAPL", 1, 100), _row("aapl", 3, 200)], {})

    assert position.ticker == "AAPL"
    assert position.quantity == 4
    assert position.average_price == pytest.approx(175)


def test_plan_replaces_the_price_of_an_emptied_holding() -> None:
    [position] = plan_average_positions([_row("AAPL", 2, 50)], {"AAPL": (0, 999)})

    assert position.existing
    assert (position.quantity, position.average_price) == (2, 50)


def test_plan_rounds_quantity_and_keeps_first_seen_order() -> None:
    planned = plan_average_positions([_row("B", 0.1, 1), _row("A", 1, 1), _row("B", 0.2, 1)], {})

    assert [p.ticker for p in planned] == ["B", "A"]
    assert planned[0].quantity == 0.3


def test_presets_registry() -> None:
    assert PRESETS["average_price"] is parse_average_price_csv
