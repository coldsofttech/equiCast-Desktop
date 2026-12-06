"""Pies kept in an investment account."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.pies.history import PieHistory
    from equicast.pies.store import PieStore

__all__ = ["PieHistory", "PieStore"]

_LAZY = {"PieHistory": "equicast.pies.history", "PieStore": "equicast.pies.store"}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value
