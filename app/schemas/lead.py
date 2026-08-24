"""Lead schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.models.enums import LeadSource, LeadStatus
from app.schemas.common import TimestampedRead


class LeadBase(BaseModel):
    title: str
    status: LeadStatus = LeadStatus.NEW
    source: LeadSource = LeadSource.OTHER
    score: int = 0
    estimated_value: Optional[float] = None
    description: Optional[str] = None
    contact_id: Optional[int] = None
    company_id: Optional[int] = None


class LeadCreate(LeadBase):
    pass


class LeadUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[LeadStatus] = None
    source: Optional[LeadSource] = None
    score: Optional[int] = None
    estimated_value: Optional[float] = None
    description: Optional[str] = None
    contact_id: Optional[int] = None
    company_id: Optional[int] = None


class LeadRead(LeadBase, TimestampedRead):
    ai_summary: Optional[str] = None
