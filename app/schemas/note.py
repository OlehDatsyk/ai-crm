"""Note schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.models.enums import RelatedEntityType
from app.schemas.common import TimestampedRead


class NoteBase(BaseModel):
    body: str
    author: Optional[str] = None
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    body: Optional[str] = None
    author: Optional[str] = None
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class NoteRead(NoteBase, TimestampedRead):
    pass
