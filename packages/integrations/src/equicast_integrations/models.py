"""The rows a reader returns."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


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

    ``dedup_key`` is the file's own id for the trade or, without one, a hash of the trade itself,
    so the same trade in two overlapping files is only counted once. ``fx_rate`` is the rate from
    the instrument's currency to the default currency; ``sdrt`` and ``fx_fee`` are in the default
    currency. ``isin`` and ``name`` are what the file says about the instrument, when it does.
    ``fx_rate_date`` is the day of the rate when the import looked it up, and ``None`` when the
    file gave the rate or none was needed.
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
    isin: str | None = None
    name: str | None = None
    fx_rate_date: str | None = None


@dataclass(frozen=True)
class InvalidRow:
    """A row that could not be used, and why."""

    row_number: int
    ticker: str | None
    reason: str


@dataclass(frozen=True)
class CorporateAction:
    """A row for a split, spin-off, merger or similar, which a trades import does not apply."""

    row_number: int
    ticker: str
    action: str


@dataclass(frozen=True)
class ParseResult:
    """The rows read from a file, the rows that were left out, and what was skipped.

    ``skipped`` counts the rows that are not trades, by the action the file gives them, and
    ``corporate_actions`` lists the ones that can change a share count.
    """

    rows: Sequence[AveragePriceRow | TradeRow]
    invalid_rows: list[InvalidRow]
    skipped: dict[str, int] = field(default_factory=dict)
    corporate_actions: list[CorporateAction] = field(default_factory=list)
