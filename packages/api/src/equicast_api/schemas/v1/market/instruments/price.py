"""Market status and prices."""

from datetime import date as Day
from datetime import datetime

from pydantic import BaseModel, Field


class MarketStatusResponse(BaseModel):
    open: bool | None = Field(
        description=(
            "Whether the regular trading session is open now. Null if the vendor is silent."
        ),
        examples=[True],
    )


class LiveQuoteResponse(BaseModel):
    price: float | None = Field(
        description="Latest price. Null until the background refresh has fetched it.",
        examples=[358.54],
    )
    previous_close: float | None = Field(
        description="The close before the latest price.", examples=[352.1]
    )
    change_percent: float | None = Field(
        description="Change since the previous close, as a fraction.", examples=[0.018]
    )
    currency: str = Field(default="", max_length=10, examples=["USD"])
    updated: datetime | None = Field(description="When the price was last fetched, in UTC.")


class HistoryResponse(BaseModel):
    """Daily prices as parallel lists, oldest first, to keep a long history small."""

    dates: list[str] = Field(description="Trading days, as ISO dates.", examples=[["2026-09-25"]])
    open: list[float] = Field(description="Opening prices.", examples=[[316.98]])
    high: list[float] = Field(description="Highest prices.", examples=[[345.34]])
    low: list[float] = Field(description="Lowest prices.", examples=[[309.9]])
    close: list[float] = Field(description="Closing prices.", examples=[[341.07]])


class CloseResponse(BaseModel):
    """The close on or before a day, with the exchange rate to another currency if asked."""

    date: Day | None = Field(
        description="The trading day the close is from. Null if the vendor has no close.",
        examples=["2026-12-04"],
    )
    close: float | None = Field(description="Closing price.", examples=[345.87])
    fx_rate: float | None = Field(
        default=None,
        description="Exchange rate from the instrument's currency to `to` on that day.",
        examples=[0.79],
    )


class IntradayResponse(BaseModel):
    """The last six months of hourly prices as parallel lists, oldest first."""

    times: list[str] = Field(
        description="Bar start times, as ISO date-times with offset.",
        examples=[["2026-11-27T09:30:00-05:00"]],
    )
    open: list[float] = Field(description="Opening prices.", examples=[[344.41]])
    high: list[float] = Field(description="Highest prices.", examples=[[345.0]])
    low: list[float] = Field(description="Lowest prices.", examples=[[343.9]])
    close: list[float] = Field(description="Closing prices.", examples=[[344.8]])
    session_start: datetime | None = Field(
        default=None, description="Start of the latest day's regular session, if known."
    )
    session_end: datetime | None = Field(
        default=None, description="End of the latest day's regular session, if known."
    )
