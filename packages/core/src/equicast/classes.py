"""Name the asset class and market cap band of an instrument."""

from __future__ import annotations

from equicast.config import catalog

#: The group of an instrument the vendor has no type or market cap for.
UNKNOWN = "Unknown"


def asset_class(quote_type: str) -> str:
    """Return a friendly name for the vendor's quote type, such as ``Stocks`` for ``EQUITY``."""
    names = catalog.section("asset_class_names", catalog.MARKET)
    return names.get(quote_type.upper(), "") or UNKNOWN


def cap_bands() -> list[str]:
    """Return the market cap band names, largest first, then ``Unknown``."""
    bands = catalog.section("market_cap_bands", catalog.MARKET)["bands"]
    return [band["name"] for band in bands] + [UNKNOWN]


def cap_band(market_cap_usd: float | None) -> str:
    """Return the band a market cap in US dollars falls in, or ``Unknown`` when it is not known."""
    if market_cap_usd is None or market_cap_usd < 0:
        return UNKNOWN
    for band in catalog.section("market_cap_bands", catalog.MARKET)["bands"]:
        if market_cap_usd >= band["min"]:
            return band["name"]
    return UNKNOWN
