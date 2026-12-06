"""How a pie's or an account's value is spread across sectors and industries."""

from pydantic import BaseModel, Field


class WeightResponse(BaseModel):
    """One slice of the total."""

    name: str = Field(description="The sector or industry, or `Other` when unknown.", examples=["Technology"])
    value: float = Field(description="What it is worth, in the user's currency.", examples=[532.77])
    percent: float = Field(description="Its share of the total, from 0 to 100.", examples=[100.0])


class AllocationResponse(BaseModel):
    """The total value spread across groups, such as asset classes or market cap bands."""

    total: float = Field(description="What everything counted is worth, in the user's currency.", examples=[532.77])
    items: list[WeightResponse] = Field(description="Each group, in the order it is shown.")


class SectorWeightResponse(WeightResponse):
    """A sector's slice, with the industries inside it."""

    industries: list[WeightResponse] = Field(description="Its industries, largest first.")


class SectorAllocationResponse(BaseModel):
    """The total value spread across sectors, largest first."""

    total: float = Field(description="What everything counted is worth, in the user's currency.", examples=[532.77])
    sectors: list[SectorWeightResponse] = Field(description="Each sector, largest first.")
