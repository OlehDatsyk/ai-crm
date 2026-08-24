"""Deal (sales pipeline opportunity) schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.models.enums import DealStage
from app.schemas.common import TimestampedRead


class DealBase(BaseModel):
    title: str
    stage: DealStage = DealStage.PROSPECTING
    value: float = 0.0
    probability: int = 10
    expected_close_date: Optional[str] = None
    notes: Optional[str] = None
    company_id: Optional[int] = None
    contact_id: Optional[int] = None
    customer_id: Optional[int] = None


class DealCreate(DealBase):
    pass


class DealUpdate(BaseModel):
    title: Optional[str] = None
    stage: Optional[DealStage] = None
    value: Optional[float] = None
    probability: Optional[int] = None
    expected_close_date: Optional[str] = None
    notes: Optional[str] = None
    company_id: Optional[int] = None
    contact_id: Optional[int] = None
    customer_id: Optional[int] = None


class DealRead(DealBase, TimestampedRead):
    ai_recommendation: Optional[str] = None
