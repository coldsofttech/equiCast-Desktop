import io

import pytest

from equicast_integrations import PROVIDERS, ImportParseError, TradeRow, detect_provider
from equicast_integrations.generic import parse_average_price_csv, parse_trades_csv


def test_every_provider_is_registered_by_its_name() -> None:
    assert {n: (p.name, p.kind) for n, p in PROVIDERS.items()} == {
        "average_price": ("average_price", "positions"),
        "trades": ("trades", "trades"),
        "trading212": ("trading212", "trades"),
    }


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (b"ticker,no_of_shares,average_price\n", "average_price"),
        (b"date,ticker,type,no_of_shares,price_native\n", "trades"),
        (b"Action,Time,ISIN,Ticker,ID\n", "trading212"),
        (b"\xef\xbb\xbfAction,Time (UTC),Ticker\n", "trading212"),
        (b"", "average_price"),
        (b"\xff\xfe", "average_price"),
        (b"nothing,useful\n", "average_price"),
    ],
)
def test_the_provider_is_picked_from_the_header(header: bytes, expected: str) -> None:
    assert detect_provider(header) == expected


def test_the_generic_readers_read_their_rows() -> None:
    average = parse_average_price_csv(
        io.BytesIO(b"ticker,no_of_shares,average_price,currency\naapl,2,10,GBX\n")
    )
    trades = parse_trades_csv(
        io.BytesIO(
            b"date,ticker,type,no_of_shares,price_native,isin\n2024-01-02,AAPL,buy,1,5,US1\n"
        )
    )

    assert [(r.ticker, r.currency) for r in average.rows] == [("aapl", "GBp")]
    assert [(r.side, r.isin) for r in trades.rows if isinstance(r, TradeRow)] == [("BUY", "US1")]


def test_a_generic_file_missing_a_column_is_refused() -> None:
    with pytest.raises(ImportParseError, match="no_of_shares"):
        parse_average_price_csv(io.BytesIO(b"ticker,average_price\n"))
