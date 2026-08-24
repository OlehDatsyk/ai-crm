"""Contact schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.schemas.common import TimestampedRead


class ContactBase(BaseModel):
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None
    company_id: Optional[int] = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None
    company_id: Optional[int] = None


class ContactRead(ContactBase, TimestampedRead):
    pass
