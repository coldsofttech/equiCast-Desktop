"""Spread a total value across sectors and industries."""

from __future__ import annotations

from dataclasses import dataclass, field

#: The sector and industry of a holding the market has no sector for.
OTHER = "Other"


@dataclass(frozen=True)
class Weight:
    """A share of the total, as a percentage."""

    name: str
    value: float
    percent: float


@dataclass(frozen=True)
class SectorWeight(Weight):
    """A sector's share of the total, with the industries inside it."""

    industries: list[Weight] = field(default_factory=list)


def _weights(totals: dict[str, float], whole: float) -> list[Weight]:
    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return [Weight(name, value, value / whole * 100) for name, value in ranked]


def by_sector(
    values: dict[str, float], classes: dict[str, tuple[str, str]]
) -> list[SectorWeight]:
    """Return each sector's share of the total value, largest first, with its industries.

    ``values`` is what each symbol is worth; ``classes`` maps a symbol to its ``(sector,
    industry)``. A symbol with no sector counts under ``Other``, and one with no industry under
    ``Other`` within its sector. A symbol worth nothing is left out.
    """
    sectors: dict[str, dict[str, float]] = {}
    for symbol, value in values.items():
        if value <= 0:
            continue
        sector, industry = classes.get(symbol, ("", ""))
        inner = sectors.setdefault(sector or OTHER, {})
        inner[industry or OTHER] = inner.get(industry or OTHER, 0.0) + value
    whole = sum(sum(inner.values()) for inner in sectors.values())
    if whole <= 0:
        return []
    ranked = _weights({name: sum(inner.values()) for name, inner in sectors.items()}, whole)
    return [
        SectorWeight(w.name, w.value, w.percent, _weights(sectors[w.name], w.value))
        for w in ranked
    ]


def by_group(
    values: dict[str, float], groups: dict[str, str], order: list[str] | None = None
) -> list[Weight]:
    """Return each group's share of the total value, largest first.

    ``groups`` maps a symbol to its group; a symbol with none counts under ``Other``. With
    ``order``, the groups it names come first in that order and the rest follow by size.
    """
    totals: dict[str, float] = {}
    for symbol, value in values.items():
        if value > 0:
            name = groups.get(symbol) or OTHER
            totals[name] = totals.get(name, 0.0) + value
    whole = sum(totals.values())
    if whole <= 0:
        return []
    ranked = _weights(totals, whole)
    if order is None:
        return ranked
    rank = {name: i for i, name in enumerate(order)}
    return sorted(ranked, key=lambda w: rank.get(w.name, len(rank)))


def weighted_rates(
    values: dict[str, float],
    rates: dict[str, dict[int, float | None]],
    minimum: float = 0.5,
) -> dict[int, float | None]:
    """Blend each symbol's growth rate per period into one, weighted by what the symbol is worth.

    ``rates`` maps a symbol to its rate for each period (in years), ``None`` where it has too
    little history. A period is blended over the symbols that have a rate, and is ``None`` unless
    they make up at least ``minimum`` of the total value. A symbol worth nothing is left out.
    """
    held = {symbol: value for symbol, value in values.items() if value > 0}
    whole = sum(held.values())
    blended: dict[int, float | None] = {}
    for years in sorted({y for per in rates.values() for y in per}):
        counted = {
            symbol: rate
            for symbol, value in held.items()
            if (rate := rates.get(symbol, {}).get(years)) is not None
        }
        covered = sum(held[symbol] for symbol in counted)
        blended[years] = (
            sum(held[symbol] * rate for symbol, rate in counted.items()) / covered
            if whole > 0 and covered > 0 and covered / whole >= minimum
            else None
        )
    return blended
