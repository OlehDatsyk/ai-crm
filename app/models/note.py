"""Note model - freeform notes attached to any entity."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import IDMixin, TimestampMixin
from app.models.enums import RelatedEntityType


class Note(Base, IDMixin, TimestampMixin):
    __tablename__ = "notes"

    body: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    related_type: Mapped[Optional[RelatedEntityType]] = mapped_column(
        Enum(RelatedEntityType), nullable=True
    )
    related_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Note id={self.id} related={self.related_type}:{self.related_id}>"
