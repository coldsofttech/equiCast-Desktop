"""Local SQLite storage."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.db.accounts import AccountRepository, AccountRow
    from equicast.db.app_settings import AppSettingsRepository
    from equicast.db.database import Database
    from equicast.db.holdings import HoldingRepository, HoldingRow
    from equicast.db.imports import ImportRepository
    from equicast.db.paths import default_db_path, default_log_dir
    from equicast.db.pies import PieHoldingRow, PieRepository, PieRow
    from equicast.db.scope import ScopeRepository, ScopeRow
    from equicast.db.settings import SettingsRepository
    from equicast.db.ticker_mappings import TickerMappingRepository, TickerMappingRow
    from equicast.db.transactions import TransactionRepository
    from equicast.db.users import UserRepository, UserRow

__all__ = [
    "AccountRepository",
    "AccountRow",
    "AppSettingsRepository",
    "Database",
    "HoldingRepository",
    "HoldingRow",
    "ImportRepository",
    "PieHoldingRow",
    "PieRepository",
    "PieRow",
    "ScopeRepository",
    "ScopeRow",
    "SettingsRepository",
    "TickerMappingRepository",
    "TickerMappingRow",
    "TransactionRepository",
    "UserRepository",
    "UserRow",
    "default_db_path",
    "default_log_dir",
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast.db.accounts": ("AccountRepository", "AccountRow"),
    "equicast.db.app_settings": ("AppSettingsRepository",),
    "equicast.db.database": ("Database",),
    "equicast.db.holdings": ("HoldingRepository", "HoldingRow"),
    "equicast.db.imports": ("ImportRepository",),
    "equicast.db.paths": ("default_db_path", "default_log_dir"),
    "equicast.db.pies": ("PieHoldingRow", "PieRepository", "PieRow"),
    "equicast.db.scope": ("ScopeRepository", "ScopeRow"),
    "equicast.db.settings": ("SettingsRepository",),
    "equicast.db.ticker_mappings": ("TickerMappingRepository", "TickerMappingRow"),
    "equicast.db.transactions": ("TransactionRepository",),
    "equicast.db.users": ("UserRepository", "UserRow"),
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
