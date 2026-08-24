"""Meeting schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.enums import MeetingStatus, RelatedEntityType
from app.schemas.common import TimestampedRead


class MeetingBase(BaseModel):
    title: str
    starts_at: datetime
    ends_at: Optional[datetime] = None
    location: Optional[str] = None
    attendees: Optional[str] = None
    agenda: Optional[str] = None
    notes: Optional[str] = None
    status: MeetingStatus = MeetingStatus.SCHEDULED
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class MeetingCreate(MeetingBase):
    pass


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    location: Optional[str] = None
    attendees: Optional[str] = None
    agenda: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[MeetingStatus] = None
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class MeetingRead(MeetingBase, TimestampedRead):
    ai_summary: Optional[str] = None
