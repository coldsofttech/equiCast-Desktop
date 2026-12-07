"""Example package. Rename it to your project's import name."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

__version__ = "0.1.0"

if TYPE_CHECKING:
    from equicast.accounts import AccountHistory, AccountStore
    from equicast.community import (
        CommunityFundFamilies,
        CommunityIndexProviders,
        CommunityTickers,
    )
    from equicast.db import default_db_path
    from equicast.errors import (
        AccountExistsError,
        AlreadyExistsError,
        AuthenticationError,
        DatabaseError,
        DuplicateImportError,
        EquiCastError,
        HoldingExistsError,
        InvalidCredentialsError,
        NotFoundError,
        PieExistsError,
        PieHoldingInUseError,
        PieNotEmptyError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownAccountError,
        UnknownHoldingError,
        UnknownImportError,
        UnknownPieError,
        UnknownTickerMappingError,
        UnknownUserError,
        UserExistsError,
        ValidationError,
    )
    from equicast.holdings import HoldingStore
    from equicast.valuation import Valuation, Valuer, total_of
    from equicast.imports import ImportStore
    from equicast.isin import IsinSource, IsinStore, ResolvedIsin, report_url
    from equicast.logs import LOG_LEVELS, setup_logging
    from equicast.market import MarketSearch
    from equicast.models import (
        Account,
        GeneralSettings,
        Holding,
        MarketSettings,
        Pie,
        PieHolding,
        Transaction,
        TransactionPage,
        User,
    )
    from equicast.allocation import SectorWeight, Weight, by_group, by_sector, weighted_rates
    from equicast.classes import asset_class, cap_band, cap_bands
    from equicast.pies import PieHistory, PieStore
    from equicast.settings import AppSettingsStore, SettingsStore
    from equicast.ticker_mapping import TickerMapper
    from equicast.transactions import TransactionStore
    from equicast.users import UserStore

__all__ = [
    "LOG_LEVELS",
    "Account",
    "AccountExistsError",
    "AccountHistory",
    "AccountStore",
    "AlreadyExistsError",
    "AppSettingsStore",
    "AuthenticationError",
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityTickers",
    "DatabaseError",
    "DuplicateImportError",
    "EquiCastError",
    "GeneralSettings",
    "Holding",
    "HoldingExistsError",
    "HoldingStore",
    "Valuation",
    "Valuer",
    "ImportStore",
    "InvalidCredentialsError",
    "IsinSource",
    "IsinStore",
    "MarketSearch",
    "MarketSettings",
    "NotFoundError",
    "Pie",
    "PieExistsError",
    "PieHolding",
    "PieHoldingInUseError",
    "PieNotEmptyError",
    "PieHistory",
    "PieStore",
    "SectorWeight",
    "Weight",
    "asset_class",
    "by_group",
    "by_sector",
    "cap_band",
    "cap_bands",
    "weighted_rates",
    "RecoveryNotSetError",
    "ResolvedIsin",
    "SettingsStore",
    "TickerMapper",
    "TooManyAttemptsError",
    "Transaction",
    "TransactionPage",
    "TransactionStore",
    "UnknownAccountError",
    "UnknownHoldingError",
    "UnknownImportError",
    "UnknownPieError",
    "UnknownTickerMappingError",
    "UnknownUserError",
    "User",
    "UserExistsError",
    "UserStore",
    "ValidationError",
    "__version__",
    "default_db_path",
    "report_url",
    "setup_logging",
    "total_of",
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast.accounts": ("AccountHistory", "AccountStore"),
    "equicast.community": ("CommunityFundFamilies", "CommunityIndexProviders", "CommunityTickers"),
    "equicast.db": ("default_db_path",),
    "equicast.errors": (
        "AccountExistsError",
        "AlreadyExistsError",
        "AuthenticationError",
        "DatabaseError",
        "DuplicateImportError",
        "EquiCastError",
        "HoldingExistsError",
        "InvalidCredentialsError",
        "NotFoundError",
        "PieExistsError",
        "PieHoldingInUseError",
        "PieNotEmptyError",
        "RecoveryNotSetError",
        "TooManyAttemptsError",
        "UnknownAccountError",
        "UnknownHoldingError",
        "UnknownImportError",
        "UnknownPieError",
        "UnknownTickerMappingError",
        "UnknownUserError",
        "UserExistsError",
        "ValidationError",
    ),
    "equicast.holdings": ("HoldingStore",),
    "equicast.valuation": ("Valuation", "Valuer", "total_of"),
    "equicast.imports": ("ImportStore",),
    "equicast.isin": ("IsinSource", "IsinStore", "ResolvedIsin", "report_url"),
    "equicast.logs": ("LOG_LEVELS", "setup_logging"),
    "equicast.market": ("MarketSearch",),
    "equicast.models": (
        "Account",
        "GeneralSettings",
        "Holding",
        "MarketSettings",
        "Pie",
        "PieHolding",
        "Transaction",
        "TransactionPage",
        "User",
    ),
    "equicast.allocation": (
        "SectorWeight",
        "Weight",
        "by_group",
        "by_sector",
        "weighted_rates",
    ),
    "equicast.classes": ("asset_class", "cap_band", "cap_bands"),
    "equicast.pies": ("PieHistory", "PieStore"),
    "equicast.settings": ("AppSettingsStore", "SettingsStore"),
    "equicast.ticker_mapping": ("TickerMapper",),
    "equicast.transactions": ("TransactionStore",),
    "equicast.users": ("UserStore",),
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
