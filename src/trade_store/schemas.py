from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TradeCreate(BaseModel):
    trade_id: str = Field(..., min_length=1, max_length=64, examples=["T1"])
    version: int = Field(..., ge=1, examples=[1])
    counter_party_id: str = Field(..., min_length=1, max_length=64, examples=["CP-1"])
    portfolio_id: str = Field(..., min_length=1, max_length=64, examples=["B1"])
    maturity_date: date = Field(..., examples=["2027-05-20"])
    created_date: date | None = Field(default=None, examples=["2026-12-13"])


class TradeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trade_id: str
    version: int
    counter_party_id: str
    portfolio_id: str
    maturity_date: date
    created_date: date
    expired: Literal["Y", "N"]


class ExpireSweepResponse(BaseModel):
    updated_count: int
    as_of_date: date
