"""Mapping a broker's tickers to market symbols.

A broker's ticker is its own (``VUSA``, ``RR``, ``BP``), and the same code can mean different
instruments on different exchanges, so it has to be mapped to the symbol the market provider uses
(``VUSA.L``). ``TickerMapper`` resolves each distinct instrument of a file in this order:

1. a mapping the user saved earlier, keyed by broker ticker and ISIN;
2. an ISIN lookup through the market provider, when one is given;
3. a guess from the ticker, the currency and the ISIN's country;
4. none, which leaves the instrument for the user to search for.

A guess is a suggestion. It is saved only once the user confirms an import.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

    from equicast.db.ticker_mappings import TickerMappingRow

#: Looks symbols up for a query, best match first; it may raise when the vendor cannot be reached.
type Search = Callable[[str], list[str]]

#: Where a symbol came from.
SAVED, ISIN, TICKER, NONE = "saved", "isin", "ticker", "none"

#: The Yahoo suffix of the home exchange for an ISIN's country, for a euro-priced listing.
_EURO_SUFFIX = {
    "DE": ".DE",
    "FR": ".PA",
    "NL": ".AS",
    "IE": ".IR",
    "IT": ".MI",
    "ES": ".MC",
    "BE": ".BR",
    "FI": ".HE",
    "PT": ".LS",
    "AT": ".VI",
}
_POUNDS = ("GBp", "GBP")
_MAX_CANDIDATES = 5
_SYMBOL_LENGTH = 20


@dataclass(frozen=True)
class ImportInstrument:
    """One instrument of a file, and the symbol it is mapped to.

    ``symbol`` is ``None`` when nothing matched. ``match`` says where it came from: ``saved``,
    ``isin``, ``ticker``, ``manual`` or ``none``. ``candidates`` are the other symbols an ISIN
    lookup found, and ``rows`` is how many rows of the file are for it.
    """

    source_ticker: str
    isin: str | None
    currency: str | None
    symbol: str | None
    match: str
    candidates: list[str] = field(default_factory=list)
    rows: int = 0


def _rank(symbol: str, currency: str | None, isin: str | None) -> int:
    """Order ISIN matches: the listing in the row's currency first, then the home exchange."""
    suffix = symbol[symbol.rfind(".") :] if "." in symbol else ""
    if currency in _POUNDS:
        return 0 if suffix == ".L" else 1
    if currency == "EUR":
        home = _EURO_SUFFIX.get((isin or "")[:2].upper())
        return 0 if suffix == home else 1 if suffix in _EURO_SUFFIX.values() else 2
    return 0 if not suffix else 1


def guess(ticker: str, isin: str | None, currency: str | None) -> str | None:
    """Guess the Yahoo symbol of a broker ticker, or ``None`` when there is no sound guess."""
    if "." in ticker:
        return ticker
    if currency == "USD":
        return ticker
    if currency in _POUNDS:
        return f"{ticker}.L"
    if currency == "EUR":
        suffix = _EURO_SUFFIX.get((isin or "")[:2].upper())
        return f"{ticker}{suffix}" if suffix else None
    return None


def _key(ticker: str, isin: str | None) -> tuple[str, str]:
    return ticker.strip().upper(), (isin or "").strip().upper()


class TickerMapper:
    """Resolve broker tickers to symbols, and keep the user's saved mappings."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import Database, TickerMappingRepository

        self._repository = TickerMappingRepository(Database(path))

    def resolve(
        self,
        user_id: int,
        source: str,
        wanted: Iterable[tuple[str, str | None, str | None]],
        search: Search | None = None,
        *,
        suggest: bool = True,
    ) -> list[ImportInstrument]:
        """Return a symbol for each distinct ``(ticker, isin, currency)``, in the order given.

        ``search`` looks an ISIN up; a lookup that fails leaves the instrument to the guess. With
        ``suggest`` off (a file whose tickers are already market symbols) nothing is looked up or
        guessed: a saved mapping applies, and any other ticker stands for itself.
        """
        saved = self._repository.saved(user_id, source)
        resolved: list[ImportInstrument] = []
        seen: set[tuple[str, str]] = set()
        for ticker, isin, currency in wanted:
            key = _key(ticker, isin)
            if key in seen:
                continue
            seen.add(key)
            # A mapping saved without an ISIN still applies to a row that has one.
            symbol = saved.get(key) or saved.get((key[0], ""))
            if symbol:
                resolved.append(ImportInstrument(ticker, isin, currency, symbol, SAVED))
            elif not suggest:
                resolved.append(ImportInstrument(ticker, isin, currency, ticker, TICKER))
            else:
                resolved.append(self._suggest(ticker, isin, currency, search))
        return resolved

    def _suggest(
        self, ticker: str, isin: str | None, currency: str | None, search: Search | None
    ) -> ImportInstrument:
        found: list[str] = []
        if isin and search is not None:
            try:
                found = list(dict.fromkeys(search(isin)))
            except Exception:  # a failed lookup must never fail the import
                found = []
        if found:
            found.sort(key=lambda symbol: _rank(symbol, currency, isin))
            return ImportInstrument(ticker, isin, currency, found[0], ISIN, found[:_MAX_CANDIDATES])
        symbol = guess(ticker, isin, currency)
        return ImportInstrument(ticker, isin, currency, symbol, TICKER if symbol else NONE)

    def save(self, user_id: int, source: str, instruments: Iterable[ImportInstrument]) -> None:
        """Remember each instrument's symbol, so the next import resolves it without asking."""
        self._repository.upsert(user_id, source, self.rows(instruments))

    @staticmethod
    def rows(instruments: Iterable[ImportInstrument]) -> list[tuple[str, str, str, str, str]]:
        """Return the ``(source_ticker, isin, symbol, exchange, currency)`` rows to store."""
        return [
            (i.source_ticker, (i.isin or "").upper(), symbol, "", i.currency or "")
            for i in instruments
            if (symbol := i.symbol)
        ]

    def mappings(self, user_id: int, query: str = "") -> list[TickerMappingRow]:
        """Return the user's saved mappings, optionally only those matching ``query``."""
        return self._repository.for_user(user_id, query)

    def update(self, user_id: int, mapping_id: int, symbol: str) -> TickerMappingRow:
        """Point a saved mapping at another symbol.

        Raises:
            ValidationError: If the symbol is empty or too long.
            UnknownTickerMappingError: If the user has no mapping with this id.
        """
        from equicast.errors import UnknownTickerMappingError, ValidationError

        symbol = symbol.strip()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        if len(symbol) > _SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be at most {_SYMBOL_LENGTH} characters")
        row = self._repository.set_symbol(user_id, mapping_id, symbol)
        if row is None:
            raise UnknownTickerMappingError("mapping not found")
        return row

    def delete(self, user_id: int, mapping_id: int) -> None:
        """Forget a mapping. Holdings already imported are not touched.

        Raises:
            UnknownTickerMappingError: If the user has no mapping with this id.
        """
        from equicast.errors import UnknownTickerMappingError

        if not self._repository.delete(user_id, mapping_id):
            raise UnknownTickerMappingError("mapping not found")
