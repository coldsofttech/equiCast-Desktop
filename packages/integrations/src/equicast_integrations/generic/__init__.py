"""The generic CSV formats: a list of positions, and a list of dated trades."""

from equicast_integrations.generic.average_price import parse_average_price_csv
from equicast_integrations.generic.trades import parse_trades_csv
from equicast_integrations.provider import ImportProvider

AVERAGE_PRICE = ImportProvider(
    name="average_price",
    label="Generic CSV: positions",
    kind="positions",
    parse=parse_average_price_csv,
    matches=lambda columns: "ticker" in columns,
)
TRADES = ImportProvider(
    name="trades",
    label="Generic CSV: trades",
    kind="trades",
    parse=parse_trades_csv,
    matches=lambda columns: {"date", "type"} <= columns,
)

__all__ = ["AVERAGE_PRICE", "TRADES", "parse_average_price_csv", "parse_trades_csv"]
