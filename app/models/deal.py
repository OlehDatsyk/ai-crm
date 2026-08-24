"""Deal model - represents an opportunity moving through the sales pipeline."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import IDMixin, TimestampMixin
from app.models.enums import DealStage


class Deal(Base, IDMixin, TimestampMixin):
    __tablename__ = "deals"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    stage: Mapped[DealStage] = mapped_column(
        Enum(DealStage), default=DealStage.PROSPECTING, nullable=False, index=True
    )
    value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    probability: Mapped[int] = mapped_column(default=10, nullable=False)
    expected_close_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    company_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    company: Mapped[Optional["Company"]] = relationship(back_populates="deals")

    contact_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True
    )
    contact: Mapped[Optional["Contact"]] = relationship(back_populates="deals")

    customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="deals")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Deal id={self.id} title={self.title!r} stage={self.stage}>"
