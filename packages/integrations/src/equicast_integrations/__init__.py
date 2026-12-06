"""Readers for the files that bring positions and trades into equiCast."""

from __future__ import annotations

__version__ = "0.1.0"

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_integrations.errors import ImportParseError
    from equicast_integrations.models import (
        AveragePriceRow,
        CorporateAction,
        InvalidRow,
        ParseResult,
        TradeRow,
    )
    from equicast_integrations.provider import ImportProvider
    from equicast_integrations.registry import PROVIDERS, detect_provider

# Each public name and the module it lives in, imported on first use.
_EXPORTS = {
    "PROVIDERS": "registry",
    "detect_provider": "registry",
    "AveragePriceRow": "models",
    "CorporateAction": "models",
    "ImportParseError": "errors",
    "ImportProvider": "provider",
    "InvalidRow": "models",
    "ParseResult": "models",
    "TradeRow": "models",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f"equicast_integrations.{module}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(_EXPORTS)


__all__ = [
    "PROVIDERS",
    "AveragePriceRow",
    "CorporateAction",
    "ImportParseError",
    "ImportProvider",
    "InvalidRow",
    "ParseResult",
    "TradeRow",
    "detect_provider",
]
