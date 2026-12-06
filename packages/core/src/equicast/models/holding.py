"""The holding model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Holding:
    """A ticker held directly in an account."""

    id: int
    account_id: int
    ticker: str
    name: str = ""
    exchange: str = ""
    instrument_type: str = ""
    website: str = ""
    quantity: float = 0.0
    average_price: float = 0.0
    currency: str = ""
