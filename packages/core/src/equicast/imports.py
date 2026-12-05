"""Importing positions from a file.

The parsers are pure: they take a file-like object and return a ``ParseResult``, or raise
``ImportParseError`` when the file itself is the wrong shape. A row that cannot be used is collected
as an ``InvalidRow`` and never stops the rest of the file. ``plan_average_positions`` turns parsed
rows into the positions an import would write, given what an account already holds, without
touching storage.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from math import isfinite
from typing import IO, TYPE_CHECKING, Any

from equicast.errors.base import ValidationError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping
    from pathlib import Path

#: Quantities are kept to the same 8 decimals as a quantity moved between a pie and its account.
QUANTITY_DECIMALS = 8

#: Broker spellings of a currency, written the way the market provider spells it.
_CURRENCY_ALIASES = {"GBX": "GBp"}

_AVERAGE_REQUIRED = ("ticker", "no_of_shares", "average_price")

#: Largest file and most rows an import reads.
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
#: Seconds a preview can be committed for.
PREVIEW_SECONDS = 15 * 60


class ImportParseError(ValidationError):
    """The file cannot be read as this kind of import, for example a required column is missing."""


@dataclass(frozen=True)
class AveragePriceRow:
    """One position from an average-price file: how many shares, at what average price."""

    row_number: int
    ticker: str
    no_of_shares: float
    average_price: float
    currency: str | None


@dataclass(frozen=True)
class InvalidRow:
    """A row that could not be used, and why."""

    row_number: int
    ticker: str | None
    reason: str


@dataclass(frozen=True)
class ParseResult:
    """The rows read from a file, and the rows that were left out."""

    rows: list[AveragePriceRow]
    invalid_rows: list[InvalidRow]


@dataclass(frozen=True)
class PlannedPosition:
    """What an import does to one ticker: the quantity and average price it ends with.

    ``existing`` is true when the account already holds the ticker, so the import extends it.
    """

    ticker: str
    add_quantity: float
    add_average_price: float
    quantity: float
    average_price: float
    existing: bool


def _read(file: IO[Any]) -> csv.DictReader[str]:
    content = file.read()
    if isinstance(content, bytes):
        try:
            content = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ImportParseError("the file is not UTF-8 text") from None
    return csv.DictReader(io.StringIO(content))


def _normalise_header(reader: csv.DictReader[str]) -> None:
    """Match column names case-insensitively and ignore spaces around them."""
    if reader.fieldnames is not None:
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]


def _clean(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def _positive(value: str | None, field: str) -> float:
    text = _clean(value)
    if text is None:
        raise ValueError(f"{field} is missing")
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        raise ValueError(f"{field} {text!r} is not a number") from None
    if not isfinite(number) or number <= 0:
        raise ValueError(f"{field} must be above 0, got {text!r}")
    return number


def parse_average_price_csv(file: IO[Any]) -> ParseResult:
    """Read ``ticker, no_of_shares, average_price`` rows, with an optional ``currency``.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    reader = _read(file)
    _normalise_header(reader)
    present = set(reader.fieldnames or [])
    missing = [column for column in _AVERAGE_REQUIRED if column not in present]
    if missing:
        raise ImportParseError(f"missing required column(s): {', '.join(missing)}")

    rows: list[AveragePriceRow] = []
    invalid: list[InvalidRow] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if not any(_clean(value) for value in row.values() if isinstance(value, str)):
            continue
        ticker = _clean(row.get("ticker"))
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            currency = _clean(row.get("currency"))
            rows.append(
                AveragePriceRow(
                    row_number=number,
                    ticker=ticker,
                    no_of_shares=_positive(row.get("no_of_shares"), "no_of_shares"),
                    average_price=_positive(row.get("average_price"), "average_price"),
                    currency=_CURRENCY_ALIASES.get(currency, currency) if currency else None,
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid)


def _combine(
    quantity: float, average_price: float, add_quantity: float, add_price: float
) -> tuple[float, float]:
    total = quantity + add_quantity
    average = (quantity * average_price + add_quantity * add_price) / total
    return round(total, QUANTITY_DECIMALS), average


def plan_average_positions(
    rows: Iterable[AveragePriceRow],
    held: Mapping[str, tuple[float, float]],
) -> list[PlannedPosition]:
    """Work out the position each ticker ends with.

    Rows for one ticker are combined at a weighted average, then added to what the account holds
    (``held`` maps an upper-case ticker to its quantity and average price). The result is in the
    order each ticker first appears.
    """
    combined: dict[str, tuple[str, float, float]] = {}
    for row in rows:
        key = row.ticker.upper()
        if key in combined:
            ticker, quantity, price = combined[key]
            quantity, price = _combine(quantity, price, row.no_of_shares, row.average_price)
            combined[key] = (ticker, quantity, price)
        else:
            combined[key] = (row.ticker, row.no_of_shares, row.average_price)

    planned: list[PlannedPosition] = []
    for key, (ticker, add_quantity, add_price) in combined.items():
        existing = key in held and held[key][0] > 0
        if existing:
            quantity, average = _combine(*held[key], add_quantity, add_price)
        else:
            quantity, average = round(add_quantity, QUANTITY_DECIMALS), add_price
        planned.append(
            PlannedPosition(ticker, add_quantity, add_price, quantity, average, key in held)
        )
    return planned


#: Import sources, by name. A new kind of file is one more entry.
PRESETS: dict[str, Callable[[IO[Any]], ParseResult]] = {
    "average_price": parse_average_price_csv,
}


@dataclass(frozen=True)
class ImportPreview:
    """What importing a file would do, before anything is written."""

    import_id: str
    account_id: int
    source: str
    positions: list[PlannedPosition]
    invalid_rows: list[InvalidRow]


@dataclass(frozen=True)
class _Pending:
    user_id: int
    account_id: int
    source: str
    file_hash: str
    row_count: int
    rows: list[AveragePriceRow]
    expires: float


class ImportStore:
    """Preview a file, then write the positions the user chose into an account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, HoldingRepository, ImportRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._imports = ImportRepository(database)
        self._pending: dict[str, _Pending] = {}

    def preview(self, user_id: int, account_id: int, source: str, content: bytes) -> ImportPreview:
        """Read a file and work out the positions it would write, without writing them.

        Raises:
            ValidationError: If the source is unknown or the file is too large, too long or
                unreadable (``ImportParseError``).
            UnknownAccountError: If the user has no account with this id.
            DuplicateImportError: If the file was already imported into the account.
        """
        import hashlib
        import time
        import uuid

        from equicast.errors import DuplicateImportError, UnknownAccountError
        from equicast.holdings import _validate

        parser = PRESETS.get(source)
        if parser is None:
            raise ValidationError(f"unknown import source {source!r}")
        if len(content) > MAX_FILE_BYTES:
            raise ValidationError(f"the file must be at most {MAX_FILE_BYTES // 1024 // 1024} MB")
        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
        file_hash = hashlib.sha256(content).hexdigest()
        if self._imports.has_batch(account_id, source, file_hash):
            raise DuplicateImportError("this file was already imported into this account")

        result = parser(io.BytesIO(content))
        if len(result.rows) + len(result.invalid_rows) > MAX_ROWS:
            raise ValidationError(f"the file must have at most {MAX_ROWS} rows")
        rows: list[AveragePriceRow] = []
        invalid = list(result.invalid_rows)
        for row in result.rows:
            try:
                _validate(row.ticker, (), row.no_of_shares, row.average_price)
            except ValidationError as error:
                invalid.append(InvalidRow(row.row_number, row.ticker, str(error)))
            else:
                rows.append(row)
        invalid.sort(key=lambda row: row.row_number)

        now = time.monotonic()
        self._pending = {key: p for key, p in self._pending.items() if p.expires > now}
        import_id = uuid.uuid4().hex
        self._pending[import_id] = _Pending(
            user_id, account_id, source, file_hash, len(rows), rows, now + PREVIEW_SECONDS
        )
        return ImportPreview(
            import_id,
            account_id,
            source,
            plan_average_positions(rows, self._held(account_id)),
            invalid,
        )

    def commit(
        self,
        user_id: int,
        import_id: str,
        tickers: Iterable[str] | None = None,
        describe: Callable[[str], tuple[str, str, str, str] | None] | None = None,
    ) -> list[PlannedPosition]:
        """Write a previewed import, all of it or only the chosen tickers, and return what was set.

        ``describe`` returns a ticker's ``(name, exchange, instrument_type, website)``; it is asked
        only for tickers the account does not hold yet, and a ticker it fails on or does not know is
        saved with its ticker alone.

        The positions are worked out again from what the account holds now, so a holding changed
        since the preview is extended from its current quantity.

        Raises:
            UnknownImportError: If the preview does not exist, has expired or is another user's.
            ValidationError: If a chosen ticker is not in the file.
            DuplicateImportError: If the file was already imported into the account.
        """
        import time

        from equicast.errors import UnknownImportError

        pending = self._pending.get(import_id)
        if pending is not None and pending.expires <= time.monotonic():
            del self._pending[import_id]
            pending = None
        if pending is None or pending.user_id != user_id:
            raise UnknownImportError("import not found or expired")

        rows = pending.rows
        if tickers is not None:
            chosen = {ticker.strip().upper() for ticker in tickers}
            unknown = chosen - {row.ticker.upper() for row in rows}
            if unknown:
                raise ValidationError(f"not in the file: {', '.join(sorted(unknown))}")
            rows = [row for row in rows if row.ticker.upper() in chosen]

        planned = plan_average_positions(rows, self._held(pending.account_id))
        details: dict[str, tuple[str, str, str, str]] = {}
        for position in planned:
            if position.existing or describe is None:
                continue
            try:
                found = describe(position.ticker)
            except Exception:  # noqa: BLE001 - a failed lookup must not block the import
                found = None
            if found:
                details[position.ticker.upper()] = found
        self._imports.apply(
            user_id,
            pending.account_id,
            pending.source,
            pending.file_hash,
            pending.row_count,
            [(p.ticker.upper(), p.quantity, p.average_price) for p in planned],
            details,
        )
        del self._pending[import_id]
        return planned

    def _held(self, account_id: int) -> dict[str, tuple[float, float]]:
        return {
            holding.ticker.upper(): (holding.quantity, holding.average_price)
            for holding in self._holdings.for_account(account_id)
        }
