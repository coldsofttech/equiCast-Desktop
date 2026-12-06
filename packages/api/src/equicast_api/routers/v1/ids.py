"""Path ids shared by the user routes, kept inside what the database can store."""

from typing import Annotated

from fastapi import Path

_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1

UserId = Annotated[int, Path(ge=_INT64_MIN, le=_INT64_MAX, description="The user's id.")]
AccountId = Annotated[int, Path(ge=_INT64_MIN, le=_INT64_MAX, description="The account's id.")]
PieId = Annotated[int, Path(ge=_INT64_MIN, le=_INT64_MAX, description="The pie's id.")]
MappingId = Annotated[
    int, Path(ge=_INT64_MIN, le=_INT64_MAX, description="The ticker mapping's id.")
]
