"""Models for importing positions into an account."""

from typing import Annotated

from equicast.imports import MAX_FILE_BYTES
from pydantic import BaseModel, Field


class ImportPreviewRequest(BaseModel):
    source: str = Field(
        max_length=40,
        description="How to read the file; `average_price` is a CSV of ticker, shares and price.",
        examples=["average_price"],
    )
    content: str = Field(
        max_length=MAX_FILE_BYTES,
        description="The text of the file.",
        examples=["ticker,no_of_shares,average_price\nAAPL,2,100\n"],
    )


class ImportCommit(BaseModel):
    tickers: list[Annotated[str, Field(max_length=20)]] | None = Field(
        default=None,
        max_length=5000,
        description="The tickers to import; leave out to import every ticker in the file.",
    )


class ImportPositionResponse(BaseModel):
    ticker: str
    add_quantity: float = Field(description="Shares in the file.")
    add_average_price: float = Field(description="Average price in the file.")
    quantity: float = Field(description="Shares held after the import.")
    average_price: float = Field(description="Average price after the import.")
    existing: bool = Field(description="The account already holds this ticker.")


class ImportInvalidRowResponse(BaseModel):
    row_number: int
    ticker: str | None = None
    reason: str


class ImportPreviewResponse(BaseModel):
    import_id: str = Field(description="Pass to commit; valid for 15 minutes.")
    source: str
    positions: list[ImportPositionResponse]
    invalid_rows: list[ImportInvalidRowResponse]


class ImportCommitResponse(BaseModel):
    positions: list[ImportPositionResponse]
