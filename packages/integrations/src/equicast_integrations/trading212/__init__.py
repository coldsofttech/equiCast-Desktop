"""The Trading 212 History export (Settings, History, Export, with Orders included)."""

from equicast_integrations.provider import ImportProvider
from equicast_integrations.trading212.parser import parse_trading212

TRADING212 = ImportProvider(
    name="trading212",
    label="Trading 212",
    kind="trades",
    parse=parse_trading212,
    matches=lambda columns: "action" in columns and bool({"time (utc)", "time"} & columns),
)

__all__ = ["TRADING212", "parse_trading212"]
