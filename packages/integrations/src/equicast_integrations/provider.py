"""What a reader for one kind of file provides."""

from __future__ import annotations

from dataclasses import dataclass
from typing import IO, TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast_integrations.models import ParseResult


@dataclass(frozen=True)
class ImportProvider:
    """A reader for one kind of file.

    ``kind`` is ``"positions"`` for a file of current positions and ``"trades"`` for dated trades.
    ``matches`` says whether a file with these (lower-case) column names is this kind of file, so
    the source can be picked from the header.
    """

    name: str
    label: str
    kind: str
    parse: Callable[[IO[Any]], ParseResult]
    matches: Callable[[set[str]], bool]
