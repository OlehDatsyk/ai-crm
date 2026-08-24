"""Customer model.

A Customer represents a converted, paying account. It links to an
optional Contact (the primary point of contact) and an optional
Company (the account/organization).
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import IDMixin, TimestampMixin
from app.models.enums import CustomerStatus


class Customer(Base, IDMixin, TimestampMixin):
    __tablename__ = "customers"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[CustomerStatus] = mapped_column(
        Enum(CustomerStatus), default=CustomerStatus.ACTIVE, nullable=False
    )
    lifetime_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    owner: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    contact_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True
    )
    contact: Mapped[Optional["Contact"]] = relationship(back_populates="customer")

    company_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    company: Mapped[Optional["Company"]] = relationship(back_populates="customers")

    deals: Mapped[List["Deal"]] = relationship(back_populates="customer")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Customer id={self.id} name={self.name!r}>"
