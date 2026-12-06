"""The readers, by name. A new kind of file is one more entry."""

from __future__ import annotations

from equicast_integrations.generic import AVERAGE_PRICE, TRADES
from equicast_integrations.provider import ImportProvider
from equicast_integrations.trading212 import TRADING212

PROVIDERS: dict[str, ImportProvider] = {
    provider.name: provider for provider in (AVERAGE_PRICE, TRADES, TRADING212)
}

#: Tried in this order; the first whose columns match wins, so the most specific comes first.
_DETECTION = (TRADING212, TRADES, AVERAGE_PRICE)


def detect_provider(content: bytes) -> str:
    """Return the name of the reader that fits a file's header, else ``"average_price"``."""
    try:
        header = content.decode("utf-8-sig").splitlines()[0]
    except UnicodeDecodeError, IndexError:
        return AVERAGE_PRICE.name
    columns = {name.strip().lower() for name in header.split(",")}
    for provider in _DETECTION:
        if provider.matches(columns):
            return provider.name
    return AVERAGE_PRICE.name
