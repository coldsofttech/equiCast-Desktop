"""The generic average-price CSV."""

from __future__ import annotations

from typing import IO, Any

from equicast_integrations.models import AveragePriceRow, InvalidRow, ParseResult
from equicast_integrations.reading import (
    clean,
    currency,
    is_blank,
    normalise_header,
    positive,
    read,
    require,
)

REQUIRED = ("ticker", "no_of_shares", "average_price")


def parse_average_price_csv(file: IO[Any]) -> ParseResult:
    """Read ``ticker, no_of_shares, average_price`` rows, with an optional ``currency``.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    reader = read(file)
    require(normalise_header(reader), REQUIRED)

    rows: list[AveragePriceRow] = []
    invalid: list[InvalidRow] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if is_blank(row):
            continue
        ticker = clean(row.get("ticker"))
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            rows.append(
                AveragePriceRow(
                    row_number=number,
                    ticker=ticker,
                    no_of_shares=positive(row.get("no_of_shares"), "no_of_shares"),
                    average_price=positive(row.get("average_price"), "average_price"),
                    currency=currency(row.get("currency")),
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid)
