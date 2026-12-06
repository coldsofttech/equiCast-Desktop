"""Models for ``/api/v1/users/{user_id}/accounts/{account_id}/holdings/{ticker}/transactions``."""

from pydantic import BaseModel, Field


class TransactionWrite(BaseModel):
    trade_date: str = Field(
        max_length=10, description="The day of the trade, as YYYY-MM-DD.", examples=["2024-01-02"]
    )
    side: str = Field(max_length=4, description="`BUY` or `SELL`.", examples=["BUY"])
    quantity: float = Field(gt=0, description="Number of shares.")
    price: float = Field(gt=0, description="Price per share in the instrument's currency.")
    fx_rate: float | None = Field(
        default=None, gt=0, description="Rate from the instrument's currency to yours, if any."
    )
    pie_id: int = Field(default=0, ge=0, description="The pie it belongs to; 0 for the account.")


class TransactionCreated(BaseModel):
    id: int


class TransactionOriginalResponse(BaseModel):
    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None = None


class TransactionResponse(BaseModel):
    id: int = Field(description="Negative for a position's opening balance, shown as a buy.")
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float = Field(description="Price per share in `currency`.")
    currency: str = ""
    fx_rate: float | None = None
    cost_price: float = Field(description="Price per share in your currency, with a buy's fees.")
    total_value: float = Field(description="Shares times `cost_price`, in your currency.")
    pie_id: int = 0
    pie_name: str = ""
    opening: bool = False
    balance: float = Field(
        default=0.0, description="Shares held in the account or pie after this trade."
    )
    realised: float | None = Field(
        default=None,
        description="A sell's profit or loss against the average cost, in your currency.",
    )
    edited_at: str | None = None
    original: TransactionOriginalResponse | None = Field(
        default=None, description="What the trade was before it was first edited."
    )


class TransactionPageResponse(BaseModel):
    total: int
    items: list[TransactionResponse]
