"""Importing positions from a file.

The readers live in ``equicast_integrations`` and are pure: they take a file-like object and return
a ``ParseResult``, or raise ``ImportParseError`` when the file itself is the wrong shape. A row that
cannot be used is collected as an ``InvalidRow`` and never stops the rest of the file.
``plan_average_positions`` and ``plan_trades`` turn parsed rows into the positions an import would
write, given what an account already holds, without touching storage.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field, replace
from decimal import Decimal
from typing import TYPE_CHECKING, TypeVar

from equicast_integrations import (
    PROVIDERS,
    AveragePriceRow,
    CorporateAction,
    ImportParseError,
    InvalidRow,
    ParseResult,
    TradeRow,
    detect_provider,
)
from equicast_integrations.generic import parse_average_price_csv, parse_trades_csv
from equicast_integrations.trading212 import parse_trading212

from equicast.errors.base import ValidationError
from equicast.ticker_mapping import NONE, SAVED, ImportInstrument

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence
    from pathlib import Path
    from typing import IO, Any

    from equicast.ticker_mapping import Search

#: Quantities are kept to the same 8 decimals as a quantity moved between a pie and its account.
QUANTITY_DECIMALS = 8

#: The date a holding's opening balance is given, so it sorts before every real trade.
OPENING_DATE = "0001-01-01"
OPENING_KEY = "opening"

#: Currencies quoted in a hundredth of a major one, by the major currency and the divisor.
MINOR_CURRENCIES = {
    "GBp": ("GBP", 100),
    "GBX": ("GBP", 100),
    "ZAc": ("ZAR", 100),
    "ILA": ("ILS", 100),
}

#: Largest file and most rows an import reads.
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
#: Seconds a preview can be committed for.
PREVIEW_SECONDS = 15 * 60

#: Where a symbol the user typed came from, in ``ImportInstrument.match``.
MANUAL = "manual"

#: Shown with a trades file in an average-cost account, whose trades become one position.
AVERAGE_COST_NOTE = (
    "Your transaction type is average cost, so these trades are folded into one position per "
    "holding. They are not kept as separate entries."
)
#: Why a positions file is refused in a per-transaction account.
POSITIONS_REFUSED = (
    "Your transaction type is per transaction, so a file of positions cannot be imported. "
    "Import a file of trades instead, or change your transaction type to average cost "
    "(possible only while no account holds shares)."
)

__all__ = [
    "MANUAL",
    "MAX_FILE_BYTES",
    "MAX_ROWS",
    "PRESETS",
    "AveragePriceRow",
    "CorporateAction",
    "ImportInstrument",
    "ImportParseError",
    "ImportPreview",
    "ImportResult",
    "ImportStore",
    "InvalidRow",
    "LedgerEntry",
    "ParseResult",
    "PlannedPosition",
    "TradePlan",
    "TradeRow",
    "detect_source",
    "parse_average_price_csv",
    "parse_trades_csv",
    "parse_trading212",
    "plan_average_positions",
    "plan_trades",
]


@dataclass(frozen=True)
class LedgerEntry:
    """A trade already in the ledger, as the planner needs it."""

    trade_date: str
    side: str
    quantity: float
    price: float


@dataclass(frozen=True)
class PlannedPosition:
    """What an import does to one ticker: the quantity and average price it ends with.

    ``existing`` is true when the account (or the pie) already holds the ticker, so the import
    extends it. ``pie_id`` is the pie it goes into, or ``0`` for the account itself.
    """

    ticker: str
    add_quantity: float
    add_average_price: float
    quantity: float
    average_price: float
    existing: bool
    currency: str = ""
    pie_id: int = 0
    #: The rate applied to the file's price, from its major currency to the default one.
    fx_rate: float = 1.0
    #: The average price as the file gives it, in ``currency``.
    original_price: float = 0.0


def split_currency(code: str) -> tuple[str, int]:
    """Return a currency's major code and how many of it make one unit (100 for ``GBp``)."""
    major, divisor = MINOR_CURRENCIES.get(code, (code, 1))
    return major.upper(), divisor


def cost_price(trade: TradeRow) -> float:
    """Return what a share of a trade cost, in the default currency.

    A price in a minor currency (pence, ``GBp``) is turned into the major one, then multiplied by
    the row's ``fx_rate`` (a row without one is taken as already in the default currency). A buy
    also carries its ``sdrt`` and ``fx_fee``, spread over its shares; a sell's fees do not change
    the average.
    """
    price = Decimal(trade.price)
    price /= split_currency(trade.currency or "")[1]
    if trade.fx_rate:
        price *= Decimal(trade.fx_rate)
    if trade.side == "BUY":
        fees = Decimal(trade.sdrt or 0) + Decimal(trade.fx_fee or 0)
        price += fees / Decimal(trade.no_of_shares)
    return float(price)


def detect_source(content: bytes) -> str:
    """Return the name of the reader that fits the file's header."""
    return detect_provider(content)


def _combine(
    quantity: float, average_price: float, add_quantity: float, add_price: float
) -> tuple[float, float]:
    total = quantity + add_quantity
    average = (quantity * average_price + add_quantity * add_price) / total
    return round(total, QUANTITY_DECIMALS), average


def plan_average_positions(
    rows: Iterable[AveragePriceRow],
    held: Mapping[str, tuple[float, float]],
    rates: Mapping[str, float] | None = None,
) -> list[PlannedPosition]:
    """Work out the position each ticker ends with.

    Rows for one ticker are combined at a weighted average, then added to what the account holds
    (``held`` maps an upper-case ticker to its quantity and average price). The result is in the
    order each ticker first appears.

    ``rates`` maps a currency, as a row spells it, to the rate from its major currency to the
    default one; a price in that currency is converted (a minor currency such as ``GBp`` is first
    turned into its major one) and a row in another currency is taken as already converted.
    """
    combined: dict[str, tuple[str, float, float]] = {}
    originals: dict[str, float] = {}
    currencies: dict[str, str] = {}
    applied: dict[str, float] = {}
    for row in rows:
        key = row.ticker.upper()
        currencies[key] = row.currency or currencies.get(key, "")
        fx_rate = (rates or {}).get(row.currency or "")
        applied[key] = fx_rate or applied.get(key, 1.0)
        price = row.average_price
        if fx_rate:
            price = float(
                Decimal(price) / split_currency(row.currency or "")[1] * Decimal(fx_rate)
            )
        if key in combined:
            ticker, quantity, total = combined[key]
            before = quantity
            quantity, total = _combine(quantity, total, row.no_of_shares, price)
            originals[key] = _combine(
                before, originals[key], row.no_of_shares, row.average_price
            )[1]
            combined[key] = (ticker, quantity, total)
        else:
            combined[key] = (row.ticker, row.no_of_shares, price)
            originals[key] = row.average_price

    planned: list[PlannedPosition] = []
    for key, (ticker, add_quantity, add_price) in combined.items():
        existing = key in held and held[key][0] > 0
        if existing:
            quantity, average = _combine(*held[key], add_quantity, add_price)
        else:
            quantity, average = round(add_quantity, QUANTITY_DECIMALS), add_price
        planned.append(
            PlannedPosition(
                ticker,
                add_quantity,
                add_price,
                quantity,
                average,
                key in held,
                currencies[key],
                fx_rate=applied[key],
                original_price=originals[key],
            )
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
            (t.trade_date, 1, t.row_number, t.side, t.no_of_shares, cost_price(t), t)
            for t in trades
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
                    next((t.currency for t in reversed(trades) if t.currency), ""),
                )
            )
    kept.sort(key=lambda row: (row.trade_date, row.row_number))
    rejected.sort(key=lambda row: row.row_number)
    return TradePlan(kept, duplicates, rejected, positions, openings)


#: The reader of each import source, by name, for callers that parse a file directly.
PRESETS: dict[str, Callable[[IO[Any]], ParseResult]] = {
    name: provider.parse for name, provider in PROVIDERS.items()
}


def _mapping_source(source: str) -> str:
    """Return the name saved mappings are filed under: a broker's own, or ``generic``."""
    return source if source == "trading212" else "generic"


def _key(ticker: str, isin: str | None) -> tuple[str, str]:
    return ticker.strip().upper(), (isin or "").strip().upper()


def _isin(row: AveragePriceRow | TradeRow) -> str | None:
    return row.isin if isinstance(row, TradeRow) else None


@dataclass(frozen=True)
class ImportPreview:
    """What importing a file would do, before anything is written.

    ``kind`` is ``"positions"`` for an average-price file and ``"trades"`` for a trades file; for
    trades, ``trades`` and ``duplicates`` list what would be added and what is already recorded,
    and a sell that cannot be covered is in ``invalid_rows``. ``instruments`` are the file's
    tickers and the symbols they map to, ``skipped`` counts the rows that are not trades by their
    action, and ``corporate_actions`` are splits and the like on an instrument being imported.
    ``notes`` say what the file will do in this account that the user might not expect, and
    ``already_imported`` are the tickers of the file imported from it earlier, which are left out.
    ``pies`` are the ``(id, name)`` of the account's pies, which an instrument can go into.
    """

    import_id: str
    account_id: int
    source: str
    positions: list[PlannedPosition]
    invalid_rows: list[InvalidRow]
    kind: str = "positions"
    trades: list[TradeRow] = field(default_factory=list)
    duplicates: list[TradeRow] = field(default_factory=list)
    instruments: list[ImportInstrument] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)
    corporate_actions: list[CorporateAction] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    already_imported: list[str] = field(default_factory=list)
    pies: list[tuple[int, str]] = field(default_factory=list)


@dataclass(frozen=True)
class ImportResult:
    """What a commit wrote: the positions set, and for trades the entries added or left out.

    ``unresolved`` are the broker tickers that had no symbol, so they were not imported.
    """

    positions: list[PlannedPosition]
    trades_added: int = 0
    duplicates_skipped: int = 0
    rejected: list[InvalidRow] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Pending:
    user_id: int
    account_id: int
    source: str
    file_hash: str
    row_count: int
    rows: Sequence[AveragePriceRow | TradeRow]
    instruments: list[ImportInstrument]
    invalid: list[InvalidRow]
    skipped: dict[str, int]
    corporate_actions: list[CorporateAction]
    already_imported: list[str]
    expires: float
    #: The rate found for each currency of an average-price file when it was previewed.
    rates: dict[str, float] = field(default_factory=dict)


def _with_symbols(
    rows: Iterable[AveragePriceRow | TradeRow], instruments: Iterable[ImportInstrument]
) -> list[AveragePriceRow | TradeRow]:
    """Return the rows under their symbols; a row whose instrument has none is left out."""
    symbols = {_key(i.source_ticker, i.isin): i.symbol for i in instruments}
    mapped: list[AveragePriceRow | TradeRow] = []
    for row in rows:
        symbol = symbols.get(_key(row.ticker, _isin(row)))
        if not symbol:
            continue
        mapped.append(row if symbol.upper() == row.ticker.upper() else replace(row, ticker=symbol))
    return mapped


_Row = TypeVar("_Row", AveragePriceRow, TradeRow)


def _by_destination(rows: Iterable[_Row], destinations: Mapping[str, int]) -> dict[int, list[_Row]]:
    """Group rows by the pie they go into (``0`` for the account), by their symbol."""
    groups: dict[int, list[_Row]] = {}
    for row in rows:
        groups.setdefault(destinations.get(row.ticker.upper(), 0), []).append(row)
    return groups


def _positions(plans: Mapping[int, TradePlan]) -> list[PlannedPosition]:
    return [
        replace(position, pie_id=pie_id)
        for pie_id, plan in plans.items()
        for position in plan.positions
    ]


class ImportStore:
    """Preview a file, then write the positions the user chose into an account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import (
            AccountRepository,
            Database,
            HoldingRepository,
            ImportRepository,
            PieRepository,
            UserRepository,
        )
        from equicast.ticker_mapping import TickerMapper

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._imports = ImportRepository(database)
        self._pies = PieRepository(database)
        self._users = UserRepository(database)
        self._mapper = TickerMapper(path)
        self._pending: dict[str, _Pending] = {}

    def preview(
        self,
        user_id: int,
        account_id: int,
        source: str,
        content: bytes,
        search: Search | None = None,
        rate: Callable[[str, str], float | None] | None = None,
        rate_on: Callable[[str, str, str], float | None] | None = None,
    ) -> ImportPreview:
        """Read a file and work out what it would write, without writing it.

        ``source`` may be ``"auto"``, which picks the reader from the header. ``search`` looks an
        ISIN up in the market, to suggest a symbol for a broker's ticker; a failed lookup leaves
        the instrument without one rather than failing the preview. ``rate`` returns the current
        rate from one currency to another; with it, the prices of an average-price file in
        another currency than the user's are converted, and a row whose rate cannot be found is
        left out as invalid. A row with no currency is taken as already in the user's. ``rate_on``
        returns the rate on a day (``YYYY-MM-DD``); with it, a trade in another currency than the
        user's, and without a rate of its own, is converted at the rate on its trade date.

        Raises:
            ValidationError: If the source is unknown, the file is too large, too long or
                unreadable (``ImportParseError``), or it is a file of positions and the user's
                transaction type is per transaction.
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
        provider = PROVIDERS.get(source)
        if provider is None:
            raise ValidationError(f"unknown import source {source!r}")
        if len(content) > MAX_FILE_BYTES:
            raise ValidationError(f"the file must be at most {MAX_FILE_BYTES // 1024 // 1024} MB")
        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
        per_transaction = self._per_transaction(user_id)
        if per_transaction and provider.kind == "positions":
            raise ValidationError(POSITIONS_REFUSED)
        file_hash = hashlib.sha256(content).hexdigest()
        done = self._imports.imported_tickers(account_id, source, file_hash)
        if done is not None and not done:  # imported before tickers were recorded
            raise DuplicateImportError("this file was already imported into this account")

        result = provider.parse(io.BytesIO(content))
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

        rates: dict[str, float] = {}
        if rate is not None:
            rows = self._convert(user_id, rows, invalid, rates, rate)
        if rate_on is not None:
            rows = self._convert_trades(user_id, rows, invalid, rate_on)

        already: list[str] = []
        if done:
            in_file = {row.ticker.upper() for row in rows}
            if rows and in_file <= done:
                raise DuplicateImportError(
                    "every ticker in this file was already imported into this account"
                )
            already = sorted(in_file & done)
            rows = [row for row in rows if row.ticker.upper() not in done]

        instruments = self._resolve(user_id, source, rows, search)
        now = time.monotonic()
        self._pending = {key: p for key, p in self._pending.items() if p.expires > now}
        import_id = uuid.uuid4().hex
        in_file = {row.ticker.upper() for row in rows}
        pending = _Pending(
            user_id,
            account_id,
            source,
            file_hash,
            len(rows),
            rows,
            instruments,
            invalid,
            result.skipped,
            [a for a in result.corporate_actions if a.ticker.upper() in in_file],
            already,
            now + PREVIEW_SECONDS,
            rates,
        )
        self._pending[import_id] = pending
        return self._preview_of(import_id, pending, instruments, {})

    def _convert(
        self,
        user_id: int,
        rows: list[AveragePriceRow | TradeRow],
        invalid: list[InvalidRow],
        rates: dict[str, float],
        rate: Callable[[str, str], float | None],
    ) -> list[AveragePriceRow | TradeRow]:
        """Find the rate of each currency in an average-price file; drop rows it is missing for."""
        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        missing: set[str] = set()
        for row in rows:
            code = row.currency if isinstance(row, AveragePriceRow) else None
            if not code or code in rates or code in missing:
                continue
            major = split_currency(code)[0]
            found = 1.0 if major == default else rate(major, default)
            if found:
                rates[code] = found
            else:
                missing.add(code)
        kept: list[AveragePriceRow | TradeRow] = []
        for row in rows:
            if isinstance(row, AveragePriceRow) and row.currency in missing:
                major = split_currency(row.currency)[0]
                reason = f"No exchange rate from {major} to {default}"
                invalid.append(InvalidRow(row.row_number, row.ticker, reason))
            else:
                kept.append(row)
        return kept

    def _convert_trades(
        self,
        user_id: int,
        rows: list[AveragePriceRow | TradeRow],
        invalid: list[InvalidRow],
        rate_on: Callable[[str, str, str], float | None],
    ) -> list[AveragePriceRow | TradeRow]:
        """Give each foreign trade without a rate the rate on its trade date; drop those missing."""
        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        found: dict[tuple[str, str], float | None] = {}
        kept: list[AveragePriceRow | TradeRow] = []
        for row in rows:
            if not isinstance(row, TradeRow) or not row.currency or row.fx_rate:
                kept.append(row)
                continue
            major = split_currency(row.currency)[0]
            if major == default:
                kept.append(row)
                continue
            key = (major, row.trade_date)
            if key not in found:
                found[key] = rate_on(major, default, row.trade_date)
            if found[key]:
                kept.append(replace(row, fx_rate=found[key], fx_rate_date=row.trade_date))
            else:
                reason = f"No exchange rate from {major} to {default} on {row.trade_date}"
                invalid.append(InvalidRow(row.row_number, row.ticker, reason))
        return kept

    def remap(
        self,
        user_id: int,
        import_id: str,
        mappings: Mapping[str, str],
        destinations: Mapping[str, int] | None = None,
    ) -> ImportPreview:
        """Work out a previewed import again with the symbols the user chose, saving nothing.

        ``mappings`` is every symbol chosen so far, by the ticker as the file gives it; they apply
        over the suggestions the preview made, and the import keeps its id and its expiry.
        ``destinations`` sends a symbol into one of the account's pies, by pie id; a symbol left
        out goes into the account.

        Raises:
            UnknownImportError: If the preview does not exist, has expired or is another user's.
            ValidationError: If a ticker is not in the file, a symbol is invalid or a pie is not
                the account's.
        """
        pending = self._live(user_id, import_id)
        return self._preview_of(
            import_id,
            pending,
            self._override(pending.instruments, mappings),
            self._destinations(pending.account_id, destinations),
        )

    def _destinations(
        self, account_id: int, destinations: Mapping[str, int] | None
    ) -> dict[str, int]:
        """Return the pie of each upper-case symbol, checking each is one of the account's."""
        wanted = {symbol.strip().upper(): pie_id for symbol, pie_id in (destinations or {}).items()}
        pies = {pie.id for pie in self._pies.for_account(account_id)}
        unknown = {pie_id for pie_id in wanted.values() if pie_id and pie_id not in pies}
        if unknown:
            raise ValidationError(f"not a pie of this account: {sorted(unknown)[0]}")
        return {symbol: pie_id for symbol, pie_id in wanted.items() if pie_id}

    def _live(self, user_id: int, import_id: str) -> _Pending:
        import time

        from equicast.errors import UnknownImportError

        pending = self._pending.get(import_id)
        if pending is not None and pending.expires <= time.monotonic():
            del self._pending[import_id]
            pending = None
        if pending is None or pending.user_id != user_id:
            raise UnknownImportError("import not found or expired")
        return pending

    def _preview_of(
        self,
        import_id: str,
        pending: _Pending,
        instruments: list[ImportInstrument],
        destinations: Mapping[str, int],
    ) -> ImportPreview:
        mapped = _with_symbols(pending.rows, instruments)
        invalid = list(pending.invalid)
        pies = [(pie.id, pie.name) for pie in self._pies.for_account(pending.account_id)]
        if PROVIDERS[pending.source].kind == "trades":
            plans = self._trade_plans(pending.user_id, pending.account_id, mapped, destinations)
            trades = sorted(
                (t for plan in plans.values() for t in plan.trades),
                key=lambda row: (row.trade_date, row.row_number),
            )
            invalid += [r for plan in plans.values() for r in plan.rejected]
            invalid.sort(key=lambda row: row.row_number)
            return ImportPreview(
                import_id,
                pending.account_id,
                pending.source,
                _positions(plans),
                invalid,
                "trades",
                trades,
                [t for plan in plans.values() for t in plan.duplicates],
                instruments,
                pending.skipped,
                pending.corporate_actions,
                self._notes(pending.user_id, trades),
                pending.already_imported,
                pies,
            )
        invalid.sort(key=lambda row: row.row_number)
        return ImportPreview(
            import_id,
            pending.account_id,
            pending.source,
            self._position_plans(pending.account_id, mapped, destinations, pending.rates),
            invalid,
            instruments=instruments,
            skipped=pending.skipped,
            corporate_actions=pending.corporate_actions,
            already_imported=pending.already_imported,
            pies=pies,
        )

    def commit(
        self,
        user_id: int,
        import_id: str,
        tickers: Iterable[str] | None = None,
        describe: Callable[[str], tuple[str, str, str, str] | None] | None = None,
        mappings: Mapping[str, str] | None = None,
        destinations: Mapping[str, int] | None = None,
    ) -> ImportResult:
        """Write a previewed import, all of it or only the chosen tickers, and return what was set.

        ``tickers`` are symbols, as the preview lists them after mapping. ``mappings`` points a
        broker's ticker at another symbol, ahead of the suggestion. An instrument with no symbol is
        left out and reported as ``unresolved``. The symbol of each imported instrument is
        remembered, if it was a suggestion or was chosen by hand, so the next import resolves it
        without asking.

        ``describe`` returns a ticker's ``(name, exchange, instrument_type, website)``; it is asked
        only for tickers the account does not hold yet, and a ticker it fails on or does not know is
        saved with its ticker alone.

        ``destinations`` sends a symbol into one of the account's pies, by pie id, instead of the
        account; a symbol new to the pie starts at a 0% target and is never also added to the
        account.

        The positions are worked out again from what the account holds now, so a holding changed
        since the preview is extended from its current quantity.

        Raises:
            UnknownImportError: If the preview does not exist, has expired or is another user's.
            ValidationError: If a chosen ticker is not in the file, a symbol is invalid or a pie is
                not the account's.
            DuplicateImportError: If the file was already imported into the account.
        """
        pending = self._live(user_id, import_id)
        if PROVIDERS[pending.source].kind == "positions" and self._per_transaction(user_id):
            raise ValidationError(POSITIONS_REFUSED)
        instruments = self._override(pending.instruments, mappings or {})
        rows = _with_symbols(pending.rows, instruments)
        if tickers is not None:
            chosen = {ticker.strip().upper() for ticker in tickers}
            unknown = chosen - {row.ticker.upper() for row in rows}
            if unknown:
                raise ValidationError(f"not in the file: {', '.join(sorted(unknown))}")
            rows = [row for row in rows if row.ticker.upper() in chosen]
            instruments = [i for i in instruments if i.symbol and i.symbol.upper() in chosen]

        where = self._destinations(pending.account_id, destinations)
        plans: dict[int, TradePlan] = {}
        if PROVIDERS[pending.source].kind == "trades":
            plans = self._trade_plans(user_id, pending.account_id, rows, where)
            planned = _positions(plans)
        else:
            planned = self._position_plans(pending.account_id, rows, where, pending.rates)
        trade_plan = plans.pop(0, None)
        in_account = [p for p in planned if not p.pie_id]
        details: dict[str, tuple[str, str, str, str]] = {}
        for position in in_account:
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
            [(p.ticker.upper(), p.quantity, p.average_price) for p in in_account],
            details,
            trade_plan,
            [i.source_ticker for i in instruments if i.symbol],
            _mapping_source(pending.source),
            self._mapper.rows(self._to_remember(pending.source, instruments)),
            {p.ticker.upper(): p.currency for p in in_account if p.currency},
            [(p.pie_id, p.ticker, p.quantity, p.average_price) for p in planned if p.pie_id],
            plans,
            {p.ticker.upper(): p.fx_rate for p in in_account},
        )
        del self._pending[import_id]
        unresolved = [i.source_ticker for i in instruments if not i.symbol]
        if PROVIDERS[pending.source].kind != "trades":
            return ImportResult(planned, unresolved=unresolved)
        every = ([trade_plan] if trade_plan else []) + list(plans.values())
        return ImportResult(
            planned,
            sum(len(plan.trades) for plan in every),
            sum(len(plan.duplicates) for plan in every),
            sorted((r for plan in every for r in plan.rejected), key=lambda r: r.row_number),
            unresolved,
        )

    def runs(
        self,
        user_id: int,
        sort: str = "created_at",
        descending: bool = True,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, object]], int]:
        """Return a page of the user's confirmed imports and how many there are in all."""
        return self._imports.runs(user_id, sort, descending, limit, offset)

    def run_holdings(self, user_id: int, run_id: int) -> list[dict[str, object]]:
        """Return the holdings an import left.

        Raises:
            UnknownImportError: If the user has no such import.
        """
        from equicast.errors import UnknownImportError

        found = self._imports.run_holdings(user_id, run_id)
        if found is None:
            raise UnknownImportError("no such import")
        return found

    def run_trades(self, user_id: int, run_id: int) -> list[dict[str, object]]:
        """Return the trades an import added.

        Raises:
            UnknownImportError: If the user has no such import.
        """
        from equicast.errors import UnknownImportError

        found = self._imports.run_trades(user_id, run_id)
        if found is None:
            raise UnknownImportError("no such import")
        return found

    def _resolve(
        self,
        user_id: int,
        source: str,
        rows: Sequence[AveragePriceRow | TradeRow],
        search: Search | None,
    ) -> list[ImportInstrument]:
        found = self._mapper.resolve(
            user_id,
            _mapping_source(source),
            [(row.ticker, _isin(row), row.currency) for row in rows],
            search,
            suggest=source == "trading212",
        )
        counts: dict[tuple[str, str], int] = {}
        for row in rows:
            key = _key(row.ticker, _isin(row))
            counts[key] = counts.get(key, 0) + 1
        return [replace(i, rows=counts.get(_key(i.source_ticker, i.isin), 0)) for i in found]

    def _override(
        self, instruments: list[ImportInstrument], mappings: Mapping[str, str]
    ) -> list[ImportInstrument]:
        """Apply symbols the user chose, by broker ticker, over the suggestions."""
        from equicast.holdings import _validate

        wanted = {ticker.strip().upper(): symbol for ticker, symbol in mappings.items()}
        unknown = wanted.keys() - {i.source_ticker.upper() for i in instruments}
        if unknown:
            raise ValidationError(f"not in the file: {', '.join(sorted(unknown))}")
        result: list[ImportInstrument] = []
        for instrument in instruments:
            symbol = wanted.get(instrument.source_ticker.upper())
            if symbol is None:
                result.append(instrument)
                continue
            symbol = _validate(symbol, (), 0, 0)
            if symbol == (instrument.symbol or "").upper():
                result.append(instrument)
            else:
                result.append(replace(instrument, symbol=symbol, match=MANUAL))
        return result

    @staticmethod
    def _to_remember(
        source: str, instruments: Iterable[ImportInstrument]
    ) -> list[ImportInstrument]:
        """Pick the symbols that were suggested or typed; a saved one is already remembered.

        A generic file's tickers are symbols already, so only one the user changed is kept.
        """
        return [
            i
            for i in instruments
            if i.symbol
            and i.match not in (SAVED, NONE)
            and (source == "trading212" or i.match == MANUAL)
        ]

    def _notes(self, user_id: int, trades: Iterable[TradeRow]) -> list[str]:
        """Say what a trades file will do that the user might not expect."""
        notes = [] if self._per_transaction(user_id) else [AVERAGE_COST_NOTE]
        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        foreign = sorted(
            {
                t.currency
                for t in trades
                if t.currency
                and t.fx_rate is None
                and split_currency(t.currency)[0] != default
            }
        )
        if foreign:
            notes.append(
                f"No exchange rate for {', '.join(foreign)} trades, so their prices are kept as "
                f"they are, not converted to {default}."
            )
        return notes

    def _per_transaction(self, user_id: int) -> bool:
        user = self._users.find_by_id(user_id)
        return user is not None and user.transaction_type == "per_transaction"

    def _trade_plans(
        self,
        user_id: int,
        account_id: int,
        rows: Sequence[AveragePriceRow | TradeRow],
        destinations: Mapping[str, int],
    ) -> dict[int, TradePlan]:
        """Plan the trades of each destination (``0`` is the account) on its own holdings."""
        derive = self._per_transaction(user_id)
        trades = [row for row in rows if isinstance(row, TradeRow)]
        return {
            pie_id: plan_trades(
                group,
                self._held(account_id, pie_id),
                self._imports.ledger(account_id, pie_id),
                self._imports.known_trades(account_id, pie_id),
                derive=derive,
            )
            for pie_id, group in _by_destination(trades, destinations).items()
        }

    def _position_plans(
        self,
        account_id: int,
        rows: Sequence[AveragePriceRow | TradeRow],
        destinations: Mapping[str, int],
        rates: Mapping[str, float] | None = None,
    ) -> list[PlannedPosition]:
        positions = [row for row in rows if isinstance(row, AveragePriceRow)]
        return [
            replace(position, pie_id=pie_id)
            for pie_id, group in _by_destination(positions, destinations).items()
            for position in plan_average_positions(group, self._held(account_id, pie_id), rates)
        ]

    def _held(self, account_id: int, pie_id: int = 0) -> dict[str, tuple[float, float]]:
        if pie_id:
            return {
                holding.symbol.upper(): (holding.quantity, holding.average_price)
                for holding in self._pies.holdings(pie_id)
            }
        return {
            holding.ticker.upper(): (holding.quantity, holding.average_price)
            for holding in self._holdings.for_account(account_id)
        }
