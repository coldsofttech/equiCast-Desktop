"""The generic trades CSV."""

from __future__ import annotations

import hashlib
from datetime import date
from typing import IO, Any

from equicast_integrations.models import InvalidRow, ParseResult, TradeRow
from equicast_integrations.reading import (
    clean,
    currency,
    is_blank,
    normalise_header,
    optional_number,
    positive,
    read,
    require,
)

REQUIRED = ("date", "ticker", "type", "no_of_shares", "price_native")


def dedup_key(
    external_id: str | None, trade_date: str, ticker: str, side: str, shares: float, price: float
) -> str:
    """Return the file's own id for a trade, or a hash that is the same for the same trade."""
    if external_id:
        return f"id:{external_id}"
    text = f"{trade_date}|{ticker.upper()}|{side}|{shares!r}|{price!r}"
    return "hash:" + hashlib.sha256(text.encode()).hexdigest()[:24]


def parse_trades_csv(file: IO[Any]) -> ParseResult:
    """Read dated trades: ``date, ticker, type, no_of_shares, price_native``.

    ``currency``, ``fx_rate`` (the rate from the instrument's currency to your default currency),
    ``sdrt``, ``fx_fee``, ``external_id`` and ``isin`` are optional.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    reader = read(file)
    require(normalise_header(reader), REQUIRED)

    rows: list[TradeRow] = []
    invalid: list[InvalidRow] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if is_blank(row):
            continue
        ticker = clean(row.get("ticker"))
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            raw_date = clean(row.get("date"))
            try:
                trade_date = date.fromisoformat(raw_date or "").isoformat()
            except ValueError:
                raise ValueError(f"date {raw_date!r} is not YYYY-MM-DD") from None
            side = (clean(row.get("type")) or "").upper()
            if side not in ("BUY", "SELL"):
                raise ValueError(f"type must be BUY or SELL, got {row.get('type')!r}")
            shares = positive(row.get("no_of_shares"), "no_of_shares")
            price = positive(row.get("price_native"), "price_native")
            fx_rate = optional_number(row.get("fx_rate"), "fx_rate")
            if fx_rate == 0:
                raise ValueError("fx_rate must be above 0")
            rows.append(
                TradeRow(
                    row_number=number,
                    trade_date=trade_date,
                    ticker=ticker,
                    side=side,
                    no_of_shares=shares,
                    price=price,
                    currency=currency(row.get("currency")),
                    fx_rate=fx_rate,
                    sdrt=optional_number(row.get("sdrt"), "sdrt"),
                    fx_fee=optional_number(row.get("fx_fee"), "fx_fee"),
                    dedup_key=dedup_key(
                        clean(row.get("external_id")), trade_date, ticker, side, shares, price
                    ),
                    isin=clean(row.get("isin")),
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid)
