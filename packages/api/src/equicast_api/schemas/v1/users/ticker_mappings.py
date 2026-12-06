"""Models for ``/api/v1/users/{user_id}/ticker-mappings``."""

from pydantic import BaseModel, Field


class TickerMappingResponse(BaseModel):
    id: int
    source: str = Field(description="The kind of file it was made for: `trading212` or `generic`.")
    source_ticker: str = Field(description="The ticker as the file gives it.", examples=["VUSA"])
    isin: str = Field(description="Empty when the file gave none.", examples=["IE00B3XXRP09"])
    symbol: str = Field(description="The market symbol it maps to.", examples=["VUSA.L"])
    exchange: str
    currency: str
    updated_at: str


class TickerMappingUpdate(BaseModel):
    symbol: str = Field(max_length=20, description="The market symbol to use.", examples=["VUSA.L"])
