"""The tables, declared once; Alembic migrations are written against these."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.db.models.account import AccountTable
    from equicast.db.models.app_setting import AppSettingTable
    from equicast.db.models.base import Base
    from equicast.db.models.holding import HoldingTable
    from equicast.db.models.import_batch import ImportBatchTable
    from equicast.db.models.import_batch_ticker import ImportBatchTickerTable
    from equicast.db.models.import_run import ImportRunHoldingTable, ImportRunTable
    from equicast.db.models.isin_override import IsinOverrideTable
    from equicast.db.models.password_history import PasswordHistoryTable
    from equicast.db.models.pie import PieTable
    from equicast.db.models.pie_holding import PieHoldingTable
    from equicast.db.models.recovery_answer import RecoveryAnswerTable
    from equicast.db.models.scope_rule import ScopeRuleTable
    from equicast.db.models.ticker_mapping import TickerMappingTable
    from equicast.db.models.transaction import TransactionTable
    from equicast.db.models.transaction_edit import TransactionEditTable
    from equicast.db.models.user import UserTable

__all__ = [
    "AccountTable",
    "AppSettingTable",
    "Base",
    "HoldingTable",
    "ImportBatchTable",
    "ImportBatchTickerTable",
    "ImportRunHoldingTable",
    "ImportRunTable",
    "IsinOverrideTable",
    "PasswordHistoryTable",
    "PieHoldingTable",
    "PieTable",
    "RecoveryAnswerTable",
    "ScopeRuleTable",
    "TickerMappingTable",
    "TransactionEditTable",
    "TransactionTable",
    "UserTable",
]

# Each public name is imported from its module the first time it is used. A table is added to
# ``Base.metadata`` only once its module is loaded; ``migrations/env.py`` loads them all.
_EXPORTS = {
    "equicast.db.models.account": ("AccountTable",),
    "equicast.db.models.app_setting": ("AppSettingTable",),
    "equicast.db.models.base": ("Base",),
    "equicast.db.models.holding": ("HoldingTable",),
    "equicast.db.models.import_batch": ("ImportBatchTable",),
    "equicast.db.models.import_batch_ticker": ("ImportBatchTickerTable",),
    "equicast.db.models.import_run": ("ImportRunHoldingTable", "ImportRunTable"),
    "equicast.db.models.isin_override": ("IsinOverrideTable",),
    "equicast.db.models.password_history": ("PasswordHistoryTable",),
    "equicast.db.models.pie": ("PieTable",),
    "equicast.db.models.pie_holding": ("PieHoldingTable",),
    "equicast.db.models.recovery_answer": ("RecoveryAnswerTable",),
    "equicast.db.models.scope_rule": ("ScopeRuleTable",),
    "equicast.db.models.ticker_mapping": ("TickerMappingTable",),
    "equicast.db.models.transaction": ("TransactionTable",),
    "equicast.db.models.transaction_edit": ("TransactionEditTable",),
    "equicast.db.models.user": ("UserTable",),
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
