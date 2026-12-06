"""A pie's value over time, shaped like an instrument's price history."""

from pydantic import BaseModel, Field

from equicast_api.schemas.v1.market.instruments.price import HistoryResponse, IntradayResponse


class PieHistoryResponse(HistoryResponse):
    """The pie's daily value as parallel lists, oldest first.

    `open`, `high`, `low` and `close` all hold the value, in the user's currency, so a chart
    can treat the pie like any other instrument.
    """

    invested: list[float] = Field(
        description="What the shares held that day cost, in the user's currency.",
        examples=[[1200.0]],
    )


class PieIntradayResponse(IntradayResponse):
    """The pie's value at each intraday bar, oldest first, with what its shares cost."""

    invested: list[float] = Field(
        description="What the shares held then cost, in the user's currency.", examples=[[1200.0]]
    )


class PieSummaryResponse(BaseModel):
    """What a pie has locked in and how it moved since the previous close."""

    realised: float = Field(
        description="Profit or loss the pie's sells locked in, in the user's currency.",
        examples=[41.2],
    )
    today_change: float | None = Field(
        description="Change in the pie's value since the previous close, in the user's currency; "
        "null when no holding has two closes.",
        examples=[-1.49],
    )
    today_pct: float | None = Field(
        description="That change as a percentage of the value at the previous close.",
        examples=[-0.28],
    )
