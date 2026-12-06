"""Models for importing positions into an account."""

from typing import Annotated

from equicast.imports import MAX_FILE_BYTES
from pydantic import BaseModel, Field


class ImportPreviewRequest(BaseModel):
    source: str = Field(
        max_length=40,
        description=(
            "How to read the file: `average_price` is a CSV of ticker, shares and price, `trades` "
            "is a CSV of dated BUY and SELL rows, `trading212` is the Trading 212 History export, "
            "and `auto` picks one from the header."
        ),
        examples=["auto"],
    )
    content: str = Field(
        max_length=MAX_FILE_BYTES,
        description="The text of the file.",
        examples=["ticker,no_of_shares,average_price\nAAPL,2,100\n"],
    )


Destinations = dict[Annotated[str, Field(max_length=20)], Annotated[int, Field(ge=0)]]


class ImportCommit(BaseModel):
    destinations: Destinations = Field(
        default_factory=dict,
        max_length=5000,
        description=(
            "The pie id each symbol goes into instead of the account. A symbol left out, or "
            "given `0`, goes into the account. A symbol new to a pie starts at a 0% target."
        ),
        examples=[{"VUSA.L": 3}],
    )
    tickers: list[Annotated[str, Field(max_length=20)]] | None = Field(
        default=None,
        max_length=5000,
        description=(
            "The symbols to import, as the preview lists them after mapping; leave out to import "
            "every one that has a symbol."
        ),
    )
    mappings: dict[Annotated[str, Field(max_length=40)], Annotated[str, Field(max_length=20)]] = (
        Field(
            default_factory=dict,
            max_length=5000,
            description=(
                "Symbols chosen in review, by the ticker as the file gives it. They replace the "
                "suggestion and are remembered for the next import."
            ),
            examples=[{"VUSA": "VUSA.L"}],
        )
    )


class ImportRemap(BaseModel):
    destinations: Destinations = Field(
        default_factory=dict,
        max_length=5000,
        description="The pie id each symbol goes into, as for a commit.",
        examples=[{"VUSA.L": 3}],
    )
    mappings: dict[Annotated[str, Field(max_length=40)], Annotated[str, Field(max_length=20)]] = (
        Field(
            default_factory=dict,
            max_length=5000,
            description=(
                "Every symbol chosen so far, by the ticker as the file gives it. They apply over "
                "the suggestions the first preview made."
            ),
            examples=[{"VUSA": "VUSA.L"}],
        )
    )


class ImportPositionResponse(BaseModel):
    ticker: str
    add_quantity: float = Field(description="Shares in the file.")
    add_average_price: float = Field(description="Average price in the file.")
    quantity: float = Field(description="Shares held after the import.")
    average_price: float = Field(description="Average price after the import.")
    existing: bool = Field(description="The account (or the pie) already holds this ticker.")
    pie_id: int = Field(default=0, description="The pie it goes into; `0` is the account.")
    currency: str = Field(
        default="", max_length=10, description="The currency of the file's price, if it gives one."
    )
    fx_rate: float = Field(
        default=1.0,
        description="The rate applied from the price's currency to yours; `1` if not converted.",
    )
    original_price: float = Field(
        default=0.0, description="Average price as the file gives it, in `currency`."
    )


class ImportPieResponse(BaseModel):
    id: int
    name: str = Field(max_length=100)


class ImportInvalidRowResponse(BaseModel):
    row_number: int
    ticker: str | None = None
    reason: str


class ImportTradeResponse(BaseModel):
    row_number: int
    trade_date: str = Field(description="YYYY-MM-DD.")
    ticker: str
    side: str = Field(description="`BUY` or `SELL`.")
    no_of_shares: float
    price: float = Field(description="Price in the instrument's currency.")
    currency: str | None = None
    fx_rate: float | None = None
    fx_rate_date: str | None = Field(
        default=None, description="YYYY-MM-DD of the rate when it was looked up; else null."
    )
    average_price: float = Field(
        description="Price per share in your currency, with a buy's fees; `price` if not converted."
    )
    sdrt: float | None = None
    fx_fee: float | None = None


class ImportInstrumentResponse(BaseModel):
    source_ticker: str = Field(description="The ticker as the file gives it.")
    isin: str | None = None
    currency: str | None = None
    symbol: str | None = Field(
        default=None, description="The market symbol it maps to; null when nothing matched."
    )
    match: str = Field(
        description="Where the symbol came from: `saved`, `isin`, `ticker`, `manual` or `none`."
    )
    candidates: list[str] = Field(
        default_factory=list, description="Other symbols an ISIN lookup found, best first."
    )
    rows: int = Field(description="Rows of the file for this instrument.")


class ImportCorporateActionResponse(BaseModel):
    row_number: int
    ticker: str
    action: str = Field(description="For example `Stock split open`; it is not applied.")


class ImportPreviewResponse(BaseModel):
    import_id: str = Field(description="Pass to commit; valid for 15 minutes.")
    source: str = Field(description="How the file was read: `average_price` or `trades`.")
    kind: str = Field(description="`positions` for an average-price file, `trades` for trades.")
    positions: list[ImportPositionResponse]
    trades: list[ImportTradeResponse] = Field(
        description="Trades that would be added, in date order; empty for an average-price file."
    )
    duplicates: list[ImportTradeResponse] = Field(
        description="Trades already imported (or repeated in the file), which are skipped."
    )
    invalid_rows: list[ImportInvalidRowResponse] = Field(
        description="Rows that cannot be used, including a sell larger than the quantity held."
    )
    instruments: list[ImportInstrumentResponse] = Field(
        description="The file's instruments and the symbols they map to."
    )
    skipped: dict[str, int] = Field(
        description="Rows that are not trades, counted by the action the file gives them."
    )
    corporate_actions: list[ImportCorporateActionResponse] = Field(
        description="Splits and the like on an imported instrument, which change a share count."
    )
    notes: list[str] = Field(
        default_factory=list,
        description="What the file will do in this account that you might not expect.",
    )
    already_imported: list[str] = Field(
        default_factory=list,
        description=(
            "Tickers of this file that were imported from it earlier; they are left out of the "
            "preview so the rest of the file can be imported."
        ),
    )
    pies: list[ImportPieResponse] = Field(
        default_factory=list, description="The account's pies, which an instrument can go into."
    )


class ImportCommitResponse(BaseModel):
    positions: list[ImportPositionResponse]
    trades_added: int = Field(
        default=0, description="Trades recorded; 0 for an average-price file."
    )
    duplicates_skipped: int = Field(default=0, description="Trades already imported, left out.")
    rejected: list[ImportInvalidRowResponse] = Field(
        default_factory=list, description="Sells left out because they exceeded the quantity held."
    )
    unresolved: list[str] = Field(
        default_factory=list, description="Tickers with no symbol, which were not imported."
    )


class ImportRunResponse(BaseModel):
    id: int = Field(description="The id of the import.")
    account_id: int = Field(description="The account it was imported into.")
    source: str = Field(description="How the file was read.")
    created_at: str = Field(description="When it was confirmed, as an ISO 8601 timestamp.")
    holdings_count: int = Field(description="How many holdings it set.")
    trades_count: int = Field(description="How many trades it added.")
    total_value: float = Field(description="The imported trades or positions, in your currency.")


class ImportRunPage(BaseModel):
    items: list[ImportRunResponse] = Field(description="The imports on this page.")
    total: int = Field(description="How many imports there are in all.")


class ImportRunHoldingResponse(BaseModel):
    ticker: str = Field(description="The holding's symbol.")
    quantity: float = Field(description="The quantity the import left.")
    average_price: float = Field(description="The average price the import left.")


class ImportRunTradeResponse(BaseModel):
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float
    currency: str | None = None
    fx_rate: float | None = None
    fx_rate_date: str | None = None
    sdrt: float | None = None
    fx_fee: float | None = None
    cost_price: float | None = Field(
        default=None, description="What a share cost in your currency, with a buy's fees."
    )
    pie_id: int = Field(description="The pie it belongs to; `0` is the account itself.")
