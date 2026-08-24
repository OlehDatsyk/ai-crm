"""Lead model."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import IDMixin, TimestampMixin
from app.models.enums import LeadSource, LeadStatus


class Lead(Base, IDMixin, TimestampMixin):
    __tablename__ = "leads"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[LeadStatus] = mapped_column(
        Enum(LeadStatus), default=LeadStatus.NEW, nullable=False, index=True
    )
    source: Mapped[LeadSource] = mapped_column(
        Enum(LeadSource), default=LeadSource.OTHER, nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_value: Mapped[Optional[float]] = mapped_column(nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    contact_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True
    )
    contact: Mapped[Optional["Contact"]] = relationship(back_populates="leads")

    company_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    company: Mapped[Optional["Company"]] = relationship(back_populates="leads")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Lead id={self.id} title={self.title!r}>"
