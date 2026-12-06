"""The Trading 212 History export."""

from __future__ import annotations

from datetime import date
from math import isfinite
from typing import IO, Any

from equicast_integrations.errors import ImportParseError
from equicast_integrations.models import CorporateAction, InvalidRow, ParseResult, TradeRow
from equicast_integrations.reading import (
    clean,
    currency,
    is_blank,
    normalise_header,
    positive,
    read,
    require,
)
from equicast_integrations.trading212 import actions

#: The time column is ``Time (UTC)`` in some exports and ``Time`` in others.
_TIME_COLUMNS = ("time (utc)", "time")

REQUIRED = (
    "action",
    "ticker",
    "no. of shares",
    "price / share",
    "currency (price / share)",
    "exchange rate",
    "id",
)


def _lenient(value: str | None) -> float | None:
    """Read a fee: blank, ``Not available`` and other text are no fee, and a sign is ignored."""
    text = clean(value)
    if text is None:
        return None
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        return None
    return abs(number) if isfinite(number) else None


def _fx_rate(value: str | None) -> float | None:
    """Return the rate from the instrument's currency to the default currency.

    The export gives the rate the other way round (default currency to the instrument's), so it is
    inverted here and nowhere else. A blank, ``Not available`` or zero rate is no rate.
    """
    rate = _lenient(value)
    return 1 / rate if rate else None


def _trade_date(value: str | None) -> str:
    text = clean(value)
    try:
        return date.fromisoformat((text or "")[:10]).isoformat()
    except ValueError:
        raise ValueError(f"time {text!r} is not a date") from None


def parse_trading212(file: IO[Any]) -> ParseResult:
    """Read the buys and sells of a Trading 212 History export.

    Every other row (deposits, withdrawals, dividends, interest, currency conversions) is skipped
    and counted by its action, and a split, spin-off or similar is also listed as a corporate
    action, because it changes a share count the import cannot see. A buy or sell whose data
    cannot be used, such as a price of ``0E-10`` left by a corporate action, is an invalid row and
    never stops the file. ``ISIN``, ``Name`` and the fee columns are used when present.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    reader = read(file)
    present = normalise_header(reader)
    require(present, REQUIRED)
    time_column = next((name for name in _TIME_COLUMNS if name in present), None)
    if time_column is None:
        raise ImportParseError("missing required column(s): time (utc)")

    rows: list[TradeRow] = []
    invalid: list[InvalidRow] = []
    skipped: dict[str, int] = {}
    corporate: list[CorporateAction] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if is_blank(row):
            continue
        action = clean(row.get("action")) or ""
        ticker = clean(row.get("ticker"))
        side = actions.side(action)
        if side is None:
            label = action or "(no action)"
            skipped[label] = skipped.get(label, 0) + 1
            if ticker and actions.is_corporate_action(action):
                corporate.append(CorporateAction(number, ticker, action))
            continue
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            order_id = clean(row.get("id"))
            rows.append(
                TradeRow(
                    row_number=number,
                    trade_date=_trade_date(row.get(time_column)),
                    ticker=ticker,
                    side=side,
                    no_of_shares=positive(row.get("no. of shares"), "no. of shares"),
                    price=positive(row.get("price / share"), "price / share"),
                    currency=currency(row.get("currency (price / share)")),
                    fx_rate=_fx_rate(row.get("exchange rate")),
                    sdrt=_lenient(row.get("stamp duty reserve tax")),
                    fx_fee=_lenient(row.get("currency conversion fee")),
                    dedup_key=f"t212:{order_id}" if order_id else _hash_key(row),
                    isin=clean(row.get("isin")),
                    name=clean(row.get("name")),
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid, skipped, corporate)


def _hash_key(row: dict[str, str | None]) -> str:
    """A key for a row with no ``ID``: the same trade in two files gets the same key."""
    from equicast_integrations.generic.trades import dedup_key

    return dedup_key(
        None,
        clean(row.get("time (utc)") or row.get("time")) or "",
        clean(row.get("ticker")) or "",
        actions.side(clean(row.get("action")) or "") or "",
        float(clean(row.get("no. of shares")) or 0),
        float(clean(row.get("price / share")) or 0),
    )
