"""Customer schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.models.enums import CustomerStatus
from app.schemas.common import TimestampedRead


class CustomerBase(BaseModel):
    name: str
    status: CustomerStatus = CustomerStatus.ACTIVE
    lifetime_value: float = 0.0
    owner: Optional[str] = None
    notes: Optional[str] = None
    contact_id: Optional[int] = None
    company_id: Optional[int] = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[CustomerStatus] = None
    lifetime_value: Optional[float] = None
    owner: Optional[str] = None
    notes: Optional[str] = None
    contact_id: Optional[int] = None
    company_id: Optional[int] = None


class CustomerRead(CustomerBase, TimestampedRead):
    pass
