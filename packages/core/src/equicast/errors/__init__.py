"""Errors raised by the library."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.errors.accounts import AccountExistsError, UnknownAccountError
    from equicast.errors.base import (
        AlreadyExistsError,
        AuthenticationError,
        DatabaseError,
        EquiCastError,
        NotFoundError,
        ValidationError,
    )
    from equicast.errors.holdings import HoldingExistsError, UnknownHoldingError
    from equicast.errors.imports import (
        DuplicateImportError,
        UnknownImportError,
        UnknownTickerMappingError,
    )
    from equicast.errors.pies import (
        PieExistsError,
        PieHoldingInUseError,
        PieNotEmptyError,
        UnknownPieError,
    )
    from equicast.errors.users import (
        InvalidCredentialsError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
        UserExistsError,
    )

__all__ = [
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
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast.errors.accounts": ("AccountExistsError", "UnknownAccountError"),
    "equicast.errors.base": (
        "AlreadyExistsError",
        "AuthenticationError",
        "DatabaseError",
        "EquiCastError",
        "NotFoundError",
        "ValidationError",
    ),
    "equicast.errors.holdings": ("HoldingExistsError", "UnknownHoldingError"),
    "equicast.errors.imports": (
        "DuplicateImportError",
        "UnknownImportError",
        "UnknownTickerMappingError",
    ),
    "equicast.errors.pies": (
        "PieExistsError",
        "PieHoldingInUseError",
        "PieNotEmptyError",
        "UnknownPieError",
    ),
    "equicast.errors.users": (
        "InvalidCredentialsError",
        "RecoveryNotSetError",
        "TooManyAttemptsError",
        "UnknownUserError",
        "UserExistsError",
    ),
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
