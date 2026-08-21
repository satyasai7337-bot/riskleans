from typing import Literal

from pydantic import BaseModel


class ReviewRequest(BaseModel):
    decision: Literal["approve", "hold", "reject"]
    reviewer: str
    notes: str | None = None
