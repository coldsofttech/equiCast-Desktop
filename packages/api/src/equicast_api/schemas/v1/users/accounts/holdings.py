"""Models for ``/api/v1/users/{user_id}/accounts/{account_id}/holdings``."""

from pydantic import BaseModel, Field


class HoldingCreate(BaseModel):
    ticker: str = Field(max_length=20, examples=["AAPL"])
    name: str = Field(default="", max_length=253, examples=["Apple Inc."])
    exchange: str = Field(default="", max_length=253, examples=["NASDAQ"])
    instrument_type: str = Field(default="", max_length=253, examples=["Equity"])
    website: str = Field(default="", max_length=253, examples=["https://www.apple.com"])
    quantity: float = Field(default=0, ge=0, description="Number of units held.")
    average_price: float = Field(default=0, ge=0, description="Average price paid per unit.")


class HoldingResponse(BaseModel):
    id: int
    ticker: str
    name: str = ""
    exchange: str = ""
    instrument_type: str = ""
    icon_url: str | None = None
    quantity: float
    average_price: float
    currency: str = Field(
        default="", description="The instrument's currency, when an import recorded it."
    )
    price: float | None = Field(
        default=None, description="Latest price per unit in your currency; null if unknown."
    )
    value: float = Field(
        default=0, description="Quantity x price in your currency; the cost while the price is unknown."
    )
    profit: float = Field(default=0, description="Value minus cost, in your currency.")
    profit_pct: float = Field(default=0, description="Profit as a percentage of cost.")
    base_currency: str = Field(
        default="",
        description="The currency the market quotes in, when it differs from yours; else empty.",
    )
    base_price: float | None = Field(
        default=None, description="Latest price per unit in the base currency; null if unknown."
    )
    base_average_price: float | None = Field(
        default=None, description="Average price paid per unit in the base currency."
    )
    base_cost: float | None = Field(
        default=None, description="Quantity x average price in the base currency."
    )
    base_approximate: bool = Field(
        default=False,
        description="True when the base cost uses today's exchange rate, not what was paid.",
    )
