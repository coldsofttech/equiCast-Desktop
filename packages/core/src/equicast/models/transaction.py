"""The transaction model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TransactionOriginal:
    """What a transaction was before it was first edited."""

    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None


@dataclass(frozen=True)
class Transaction:
    """One buy or sell of a holding, in the account or in one of its pies.

    ``price`` is in the instrument's ``currency``; ``cost_price`` is in the default currency, with
    a buy's fees. ``opening`` marks a position's opening balance, shown as a buy. ``pie_id`` is
    ``0`` for the account itself. ``balance`` is the shares held in that position after the trade;
    ``realised`` is a sell's profit or loss against the average cost, in the default currency.
    """

    id: int
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float
    currency: str
    cost_price: float
    pie_id: int = 0
    pie_name: str = ""
    fx_rate: float | None = None
    edited_at: str | None = None
    original: TransactionOriginal | None = None
    opening: bool = False
    balance: float = 0.0
    realised: float | None = None


@dataclass(frozen=True)
class TransactionPage:
    """One page of a holding's transactions, in the order asked for."""

    total: int
    items: list[Transaction]
