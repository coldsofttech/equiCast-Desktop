"""Errors about importing positions from a file."""

from equicast.errors.base import AlreadyExistsError, NotFoundError


class DuplicateImportError(AlreadyExistsError):
    """Raised when this file has already been imported into the account."""


class UnknownImportError(NotFoundError):
    """Raised when an import to commit does not exist or has expired."""
