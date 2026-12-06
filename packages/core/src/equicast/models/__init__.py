"""Data held by the library."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.models.account import Account
    from equicast.models.dividend import DividendPayment
    from equicast.models.holding import Holding
    from equicast.models.instrument_stats import InstrumentStats, PriceRange
    from equicast.models.pie import Pie
    from equicast.models.pie_holding import PieHolding
    from equicast.models.settings import GeneralSettings, MarketSettings
    from equicast.models.transaction import Transaction, TransactionOriginal, TransactionPage
    from equicast.models.user import User

__all__ = [
    "Account",
    "DividendPayment",
    "GeneralSettings",
    "Holding",
    "InstrumentStats",
    "MarketSettings",
    "Pie",
    "PieHolding",
    "PriceRange",
    "Transaction",
    "TransactionOriginal",
    "TransactionPage",
    "User",
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast.models.account": ("Account",),
    "equicast.models.dividend": ("DividendPayment",),
    "equicast.models.holding": ("Holding",),
    "equicast.models.instrument_stats": ("InstrumentStats", "PriceRange"),
    "equicast.models.pie": ("Pie",),
    "equicast.models.pie_holding": ("PieHolding",),
    "equicast.models.settings": ("GeneralSettings", "MarketSettings"),
    "equicast.models.transaction": ("Transaction", "TransactionOriginal", "TransactionPage"),
    "equicast.models.user": ("User",),
}
_LAZY = {name: module for module, names in _EXPORTS.items() for name in names}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
