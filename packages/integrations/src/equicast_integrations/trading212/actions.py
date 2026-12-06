"""How a Trading 212 History row is classified by its ``Action``."""

from __future__ import annotations

#: The order types that open or close a position, in the spelling the export uses (lower case).
BUYS = frozenset({"market buy", "limit buy", "stop buy", "stop limit buy"})
SELLS = frozenset({"market sell", "limit sell", "stop sell", "stop limit sell"})

#: Words in an action that mean the share count or the instrument itself changed.
_CORPORATE_WORDS = (
    "split",
    "spin",
    "acquisition",
    "merger",
    "consolidation",
    "stock distribution",
    "stock dividend",
    "conversion",
    "reorganisation",
    "reorganization",
)


def side(action: str) -> str | None:
    """Return ``"BUY"`` or ``"SELL"`` for a trade action, else ``None``."""
    key = action.strip().lower()
    if key in BUYS:
        return "BUY"
    if key in SELLS:
        return "SELL"
    return None


def is_corporate_action(action: str) -> bool:
    """Return whether an action can change a share count, such as a split or a spin-off.

    A currency conversion is not one: it moves cash, not shares.
    """
    key = action.strip().lower()
    if key.startswith("currency conversion"):
        return False
    return any(word in key for word in _CORPORATE_WORDS)
