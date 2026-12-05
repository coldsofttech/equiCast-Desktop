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
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from math import isfinite
from typing import IO, TYPE_CHECKING, Any

from equicast.errors.base import ValidationError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence
    from pathlib import Path

#: Quantities are kept to the same 8 decimals as a quantity moved between a pie and its account.
QUANTITY_DECIMALS = 8

#: Broker spellings of a currency, written the way the market provider spells it.
_CURRENCY_ALIASES = {"GBX": "GBp"}

_AVERAGE_REQUIRED = ("ticker", "no_of_shares", "average_price")
_TRADES_REQUIRED = ("date", "ticker", "type", "no_of_shares", "price_native")

#: The date a holding's opening balance is given, so it sorts before every real trade.
OPENING_DATE = "0001-01-01"
OPENING_KEY = "opening"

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
class TradeRow:
    """One dated BUY or SELL from a trades file.

    ``dedup_key`` is the file's ``external_id`` or, without one, a hash of the trade itself, so the
    same trade in two overlapping files is only counted once.
    """

    row_number: int
    trade_date: str
    ticker: str
    side: str
    no_of_shares: float
    price: float
    currency: str | None
    fx_rate: float | None
    sdrt: float | None
    fx_fee: float | None
    dedup_key: str


@dataclass(frozen=True)
class LedgerEntry:
    """A trade already in the ledger, as the planner needs it."""

    trade_date: str
    side: str
    quantity: float
    price: float


@dataclass(frozen=True)
class InvalidRow:
    """A row that could not be used, and why."""

    row_number: int
    ticker: str | None
    reason: str


@dataclass(frozen=True)
class ParseResult:
    """The rows read from a file, and the rows that were left out."""

    rows: Sequence[AveragePriceRow | TradeRow]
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


def _optional_number(value: str | None, field: str) -> float | None:
    text = _clean(value)
    if text is None:
        return None
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        raise ValueError(f"{field} {text!r} is not a number") from None
    if not isfinite(number) or number < 0:
        raise ValueError(f"{field} must be 0 or more, got {text!r}")
    return number


def _dedup_key(
    external_id: str | None, trade_date: str, ticker: str, side: str, shares: float, price: float
) -> str:
    if external_id:
        return f"id:{external_id}"
    import hashlib

    text = f"{trade_date}|{ticker.upper()}|{side}|{shares!r}|{price!r}"
    return "hash:" + hashlib.sha256(text.encode()).hexdigest()[:24]


def parse_trades_csv(file: IO[Any]) -> ParseResult:
    """Read dated trades: ``date, ticker, type, no_of_shares, price_native``.

    ``currency``, ``fx_rate`` (the rate from the instrument's currency to your default currency),
    ``sdrt``, ``fx_fee`` and ``external_id`` are optional, and ``isin`` is accepted and ignored.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    reader = _read(file)
    _normalise_header(reader)
    present = set(reader.fieldnames or [])
    missing = [column for column in _TRADES_REQUIRED if column not in present]
    if missing:
        raise ImportParseError(f"missing required column(s): {', '.join(missing)}")

    rows: list[TradeRow] = []
    invalid: list[InvalidRow] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if not any(_clean(value) for value in row.values() if isinstance(value, str)):
            continue
        ticker = _clean(row.get("ticker"))
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            raw_date = _clean(row.get("date"))
            try:
                trade_date = date.fromisoformat(raw_date or "").isoformat()
            except ValueError:
                raise ValueError(f"date {raw_date!r} is not YYYY-MM-DD") from None
            side = (_clean(row.get("type")) or "").upper()
            if side not in ("BUY", "SELL"):
                raise ValueError(f"type must be BUY or SELL, got {row.get('type')!r}")
            shares = _positive(row.get("no_of_shares"), "no_of_shares")
            price = _positive(row.get("price_native"), "price_native")
            fx_rate = _optional_number(row.get("fx_rate"), "fx_rate")
            if fx_rate == 0:
                raise ValueError("fx_rate must be above 0")
            currency = _clean(row.get("currency"))
            rows.append(
                TradeRow(
                    row_number=number,
                    trade_date=trade_date,
                    ticker=ticker,
                    side=side,
                    no_of_shares=shares,
                    price=price,
                    currency=_CURRENCY_ALIASES.get(currency, currency) if currency else None,
                    fx_rate=fx_rate,
                    sdrt=_optional_number(row.get("sdrt"), "sdrt"),
                    fx_fee=_optional_number(row.get("fx_fee"), "fx_fee"),
                    dedup_key=_dedup_key(
                        _clean(row.get("external_id")), trade_date, ticker, side, shares, price
                    ),
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid)


def detect_source(content: bytes) -> str:
    """Return ``"trades"`` when the header has the trade columns, else ``"average_price"``."""
    try:
        header = content.decode("utf-8-sig").splitlines()[0]
    except UnicodeDecodeError, IndexError:
        return "average_price"
    columns = {name.strip().lower() for name in header.split(",")}
    return "trades" if {"date", "type"} <= columns else "average_price"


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


@dataclass(frozen=True)
class TradePlan:
    """What a trades file does: the trades to add, those left out, and the positions they leave."""

    trades: list[TradeRow]
    duplicates: list[TradeRow]
    rejected: list[InvalidRow]
    positions: list[PlannedPosition]
    #: ``(ticker, quantity, average_price)`` opening balances to record before the new trades.
    openings: list[tuple[str, float, float]]


_EPSILON = Decimal(10) ** -QUANTITY_DECIMALS


def plan_trades(
    rows: Iterable[TradeRow],
    held: Mapping[str, tuple[float, float]],
    ledger: Mapping[str, Sequence[LedgerEntry]],
    known: Iterable[tuple[str, str]],
    *,
    derive: bool,
) -> TradePlan:
    """Replay trades by date and work out the position each ticker ends with.

    ``held`` maps an upper-case ticker to the quantity and average price the account holds,
    ``ledger`` maps it to the trades already recorded, and ``known`` is the ``(ticker, dedup_key)``
    of every one. A trade already known, or repeated in the file, is a duplicate. A sell larger
    than the quantity held on its date is rejected and the rest carry on.

    With ``derive`` (a per-transaction account) the position is rebuilt from the ledger, so a
    holding with no entries yet counts as an opening balance and a trade dated before existing ones
    is replayed in order. Otherwise the replay starts from what the account holds.
    """
    seen = {(ticker.upper(), key) for ticker, key in known}
    by_ticker: dict[str, list[TradeRow]] = {}
    duplicates: list[TradeRow] = []
    for row in rows:
        mark = (row.ticker.upper(), row.dedup_key)
        if mark in seen:
            duplicates.append(row)
            continue
        seen.add(mark)
        by_ticker.setdefault(row.ticker.upper(), []).append(row)

    kept: list[TradeRow] = []
    rejected: list[InvalidRow] = []
    positions: list[PlannedPosition] = []
    openings: list[tuple[str, float, float]] = []
    for key, trades in by_ticker.items():
        quantity = average = Decimal(0)
        # (date, existing before new, order, side, shares, price, the new trade or None)
        events: list[tuple[str, int, int, str, float, float, TradeRow | None]] = []
        if derive:
            entries = list(ledger.get(key, ()))
            if not entries and held.get(key, (0.0, 0.0))[0] > 0:
                openings.append((key, *held[key]))
                entries = [LedgerEntry(OPENING_DATE, "BUY", *held[key])]
            events += [
                (e.trade_date, 0, i, e.side, e.quantity, e.price, None)
                for i, e in enumerate(entries)
            ]
        elif key in held:
            quantity, average = Decimal(held[key][0]), Decimal(held[key][1])
        events += [
            (t.trade_date, 1, t.row_number, t.side, t.no_of_shares, t.price, t) for t in trades
        ]
        events.sort(key=lambda event: event[:3])

        net = bought = cost = Decimal(0)
        applied = 0
        for _, _, _, side, shares_f, price_f, trade in events:
            shares, price = Decimal(shares_f), Decimal(price_f)
            if side == "BUY":
                average = (quantity * average + shares * price) / (quantity + shares)
                quantity += shares
                if trade is not None:
                    net, bought, cost = net + shares, bought + shares, cost + shares * price
            elif trade is not None and shares - quantity > _EPSILON:
                rejected.append(
                    InvalidRow(
                        trade.row_number,
                        trade.ticker,
                        f"sells {trade.no_of_shares:g} but only {float(quantity):g} held on "
                        f"{trade.trade_date}",
                    )
                )
                continue
            else:
                quantity = max(quantity - shares, Decimal(0))
                if trade is not None:
                    net -= shares
            if trade is not None:
                kept.append(trade)
                applied += 1
        if applied:
            positions.append(
                PlannedPosition(
                    trades[0].ticker,
                    float(round(net, QUANTITY_DECIMALS)),
                    float(cost / bought) if bought else 0.0,
                    float(round(quantity, QUANTITY_DECIMALS)),
                    float(average),
                    key in held,
                )
            )
    kept.sort(key=lambda row: (row.trade_date, row.row_number))
    rejected.sort(key=lambda row: row.row_number)
    return TradePlan(kept, duplicates, rejected, positions, openings)


#: Import sources, by name. A new kind of file is one more entry.
PRESETS: dict[str, Callable[[IO[Any]], ParseResult]] = {
    "average_price": parse_average_price_csv,
    "trades": parse_trades_csv,
}


@dataclass(frozen=True)
class ImportPreview:
    """What importing a file would do, before anything is written.

    ``kind`` is ``"positions"`` for an average-price file and ``"trades"`` for a trades file; for
    trades, ``trades`` and ``duplicates`` list what would be added and what is already recorded,
    and a sell that cannot be covered is in ``invalid_rows``.
    """

    import_id: str
    account_id: int
    source: str
    positions: list[PlannedPosition]
    invalid_rows: list[InvalidRow]
    kind: str = "positions"
    trades: list[TradeRow] = field(default_factory=list)
    duplicates: list[TradeRow] = field(default_factory=list)


@dataclass(frozen=True)
class ImportResult:
    """What a commit wrote: the positions set, and for trades the entries added or left out."""

    positions: list[PlannedPosition]
    trades_added: int = 0
    duplicates_skipped: int = 0
    rejected: list[InvalidRow] = field(default_factory=list)


@dataclass(frozen=True)
class _Pending:
    user_id: int
    account_id: int
    source: str
    file_hash: str
    row_count: int
    rows: Sequence[AveragePriceRow | TradeRow]
    expires: float


class ImportStore:
    """Preview a file, then write the positions the user chose into an account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import (
            AccountRepository,
            Database,
            HoldingRepository,
            ImportRepository,
            UserRepository,
        )

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._imports = ImportRepository(database)
        self._users = UserRepository(database)
        self._pending: dict[str, _Pending] = {}

    def preview(self, user_id: int, account_id: int, source: str, content: bytes) -> ImportPreview:
        """Read a file and work out what it would write, without writing it.

        ``source`` may be ``"auto"``, which picks ``trades`` or ``average_price`` from the header.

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

        if source == "auto":
            source = detect_source(content)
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
        rows: list[AveragePriceRow | TradeRow] = []
        invalid = list(result.invalid_rows)
        for row in result.rows:
            price = row.price if isinstance(row, TradeRow) else row.average_price
            try:
                _validate(row.ticker, (), row.no_of_shares, price)
            except ValidationError as error:
                invalid.append(InvalidRow(row.row_number, row.ticker, str(error)))
            else:
                rows.append(row)

        now = time.monotonic()
        self._pending = {key: p for key, p in self._pending.items() if p.expires > now}
        import_id = uuid.uuid4().hex
        self._pending[import_id] = _Pending(
            user_id, account_id, source, file_hash, len(rows), rows, now + PREVIEW_SECONDS
        )
        if source == "trades":
            plan = self._plan_trades(user_id, account_id, rows)
            invalid += plan.rejected
            invalid.sort(key=lambda row: row.row_number)
            return ImportPreview(
                import_id,
                account_id,
                source,
                plan.positions,
                invalid,
                "trades",
                plan.trades,
                plan.duplicates,
            )
        invalid.sort(key=lambda row: row.row_number)
        return ImportPreview(
            import_id,
            account_id,
            source,
            plan_average_positions(
                [row for row in rows if isinstance(row, AveragePriceRow)],
                self._held(account_id),
            ),
            invalid,
        )

    def commit(
        self,
        user_id: int,
        import_id: str,
        tickers: Iterable[str] | None = None,
        describe: Callable[[str], tuple[str, str, str, str] | None] | None = None,
    ) -> ImportResult:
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

        trade_plan: TradePlan | None = None
        if pending.source == "trades":
            trade_plan = self._plan_trades(user_id, pending.account_id, rows)
            planned = trade_plan.positions
        else:
            planned = plan_average_positions(
                [row for row in rows if isinstance(row, AveragePriceRow)],
                self._held(pending.account_id),
            )
        details: dict[str, tuple[str, str, str, str]] = {}
        for position in planned:
            if position.existing or describe is None:
                continue
            try:
                found = describe(position.ticker)
            except Exception:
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
            trade_plan,
        )
        del self._pending[import_id]
        if trade_plan is None:
            return ImportResult(planned)
        return ImportResult(
            planned,
            len(trade_plan.trades),
            len(trade_plan.duplicates),
            trade_plan.rejected,
        )

    def _plan_trades(
        self, user_id: int, account_id: int, rows: Sequence[AveragePriceRow | TradeRow]
    ) -> TradePlan:
        trades = [row for row in rows if isinstance(row, TradeRow)]
        user = self._users.find_by_id(user_id)
        return plan_trades(
            trades,
            self._held(account_id),
            self._imports.ledger(account_id),
            self._imports.known_trades(account_id),
            derive=user is not None and user.transaction_type == "per_transaction",
        )

    def _held(self, account_id: int) -> dict[str, tuple[float, float]]:
        return {
            holding.ticker.upper(): (holding.quantity, holding.average_price)
            for holding in self._holdings.for_account(account_id)
        }
