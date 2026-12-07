"""Investment accounts (ISA, GIA and so on) kept in the local SQLite database."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.accounts.history import AccountHistory
    from equicast.accounts.store import AccountStore

__all__ = ["AccountHistory", "AccountStore"]

_LAZY = {
    "AccountHistory": "equicast.accounts.history",
    "AccountStore": "equicast.accounts.store",
}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value
