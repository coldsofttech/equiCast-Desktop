import io
from pathlib import Path

import pytest

from equicast_integrations import ImportParseError, ParseResult, TradeRow
from equicast_integrations.trading212 import parse_trading212

FIXTURES = Path(__file__).parents[4] / "tests" / "fixtures" / "imports" / "trading212"

HEADER = (
    "Action,Time (UTC),ISIN,Ticker,Name,ID,No. of shares,Price / share,"
    "Currency (Price / share),Exchange rate,Stamp duty reserve tax,Currency conversion fee\n"
)


def _parse(text: str | bytes) -> ParseResult:
    data = text.encode() if isinstance(text, str) else text
    return parse_trading212(io.BytesIO(data))


def _rows(result: ParseResult) -> list[TradeRow]:
    return [row for row in result.rows if isinstance(row, TradeRow)]


def _trades(text: str) -> list[TradeRow]:
    return _rows(_parse(HEADER + text))


def test_a_real_shaped_export_gives_its_trades_and_counts_the_rest() -> None:
    with (FIXTURES / "trading212-2023.csv").open("rb") as file:
        result = parse_trading212(file)

    assert [(r.ticker, r.side, r.no_of_shares) for r in _rows(result)] == [
        ("AAPL", "BUY", 2),
        ("VUSA", "BUY", 3),
        ("AAPL", "SELL", 1),
    ]
    assert result.skipped == {
        "Deposit": 1,
        "Dividend (Ordinary)": 1,
        "Stock split open": 1,
        "Interest on cash": 1,
    }
    assert [(a.ticker, a.action) for a in result.corporate_actions] == [
        ("TSLA", "Stock split open")
    ]
    assert [(r.row_number, r.ticker) for r in result.invalid_rows] == [(8, "TSLA")]
    assert "0E-10" in result.invalid_rows[0].reason


@pytest.mark.parametrize(
    ("action", "side"),
    [
        ("Market buy", "BUY"),
        ("Limit buy", "BUY"),
        ("Stop buy", "BUY"),
        ("Stop limit buy", "BUY"),
        ("Market sell", "SELL"),
        ("Limit sell", "SELL"),
        ("Stop sell", "SELL"),
        ("Stop limit sell", "SELL"),
    ],
)
def test_every_order_type_is_a_trade(action: str, side: str) -> None:
    (trade,) = _trades(f"{action},2023-01-05 14:30:12,US1,AAPL,Apple,A1,2,10,USD,1,,\n")

    assert trade.side == side


def test_the_exchange_rate_is_inverted_to_native_to_default() -> None:
    # The export gives default-to-native: 1 GBP buys 1.25 USD, so 1 USD is worth 0.8 GBP.
    (trade,) = _trades("Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,A1,2,10,USD,1.25,,\n")

    assert trade.fx_rate == pytest.approx(0.8)


@pytest.mark.parametrize("rate", ["", "Not available", "0"])
def test_a_missing_or_zero_exchange_rate_is_no_rate(rate: str) -> None:
    (trade,) = _trades(f"Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,A1,2,10,USD,{rate},,\n")

    assert trade.fx_rate is None


def test_gbx_is_read_as_pence_and_fees_as_default_currency() -> None:
    (trade,) = _trades(
        "Market buy,2023-01-05 14:30:12,GB1,VOD,Vodafone,A1,100,69.4,GBX,1,0.35,0.2\n"
    )

    assert (trade.currency, trade.sdrt, trade.fx_fee) == ("GBp", 0.35, 0.2)


def test_the_time_may_carry_milliseconds_or_a_t() -> None:
    a, b = _trades(
        "Market buy,2023-01-05T14:30:12.123Z,US1,AAPL,Apple,A1,1,10,USD,1,,\n"
        "Market buy,2023-01-06 14:30:12.123,US1,AAPL,Apple,A2,1,10,USD,1,,\n"
    )

    assert (a.trade_date, b.trade_date) == ("2023-01-05", "2023-01-06")


def test_the_order_id_is_the_dedup_key_and_a_row_without_one_gets_a_hash() -> None:
    with_id, without = _trades(
        "Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,EOF1,1,10,USD,1,,\n"
        "Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,,1,10,USD,1,,\n"
    )

    assert with_id.dedup_key == "t212:EOF1"
    assert without.dedup_key.startswith("hash:")


def test_isin_and_name_are_kept_and_may_be_absent() -> None:
    (trade,) = _trades("Market buy,2023-01-05 14:30:12,,AAPL,,A1,1,10,USD,1,,\n")

    assert (trade.isin, trade.name) == (None, None)


def test_the_optional_columns_may_be_missing_from_the_file() -> None:
    text = (
        "Action,Time,Ticker,No. of shares,Price / share,Currency (Price / share),"
        "Exchange rate,ID\nMarket buy,2023-01-05 14:30:12,AAPL,1,10,USD,1,A1\n"
    )

    (trade,) = _rows(_parse(text))

    assert (trade.isin, trade.sdrt, trade.fx_fee) == (None, None, None)


def test_a_bad_row_is_collected_and_the_file_goes_on() -> None:
    result = _parse(
        HEADER
        + "Market buy,not a date,US1,AAPL,Apple,A1,1,10,USD,1,,\n"
        + "Market buy,2023-01-05 14:30:12,US1,,Apple,A2,1,10,USD,1,,\n"
        + "Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,A3,x,10,USD,1,,\n"
        + "Market buy,2023-01-05 14:30:12,US1,AAPL,Apple,A4,1,10,USD,1,,\n"
    )

    assert len(_rows(result)) == 1
    assert [r.row_number for r in result.invalid_rows] == [2, 3, 4]


def test_a_bom_crlf_and_quoted_commas_are_accepted() -> None:
    text = (
        "﻿"
        + HEADER.replace("\n", "\r\n")
        + 'Market buy,2023-01-05 14:30:12,US1,AAPL,"Apple, Inc.",A1,1,10,USD,1,,\r\n'
    )

    (trade,) = _rows(_parse(text.encode("utf-8")))

    assert trade.name == "Apple, Inc."


def test_missing_columns_are_all_named() -> None:
    with pytest.raises(ImportParseError, match=r"action.*id"):
        _parse("Time,Ticker\n")
    with pytest.raises(ImportParseError, match="time"):
        _parse(
            "Action,Ticker,No. of shares,Price / share,Currency (Price / share),Exchange rate,ID\n"
        )


def test_a_file_that_is_not_utf8_is_refused() -> None:
    with pytest.raises(ImportParseError, match="UTF-8"):
        _parse(b"\xff\xfe\x00")


@pytest.mark.parametrize(
    "action",
    ["Stock split close", "Spin-off", "Acquisition", "Merger", "Stock distribution"],
)
def test_corporate_actions_are_flagged_and_a_conversion_is_not(action: str) -> None:
    result = _parse(HEADER + f"{action},2023-01-05 14:30:12,US1,AAPL,Apple,A1,1,,,,,\n")
    conversion = _parse(HEADER + "Currency conversion,2023-01-05 14:30:12,,AAPL,,A2,,,,,,\n")

    assert [a.action for a in result.corporate_actions] == [action]
    assert conversion.corporate_actions == []
