"""The trades of a holding, which can be added, edited and deleted."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.transactions.store import TransactionStore

__all__ = ["TransactionStore"]

_LAZY = {"TransactionStore": "equicast.transactions.store"}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value
