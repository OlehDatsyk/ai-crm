"""Task model.

Tasks can optionally be linked to any other entity (company, contact,
customer, lead, deal, meeting) using a generic ``related_type`` /
``related_id`` pair rather than a dedicated foreign key per entity.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import IDMixin, TimestampMixin
from app.models.enums import RelatedEntityType, TaskPriority, TaskStatus


class Task(Base, IDMixin, TimestampMixin):
    __tablename__ = "tasks"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.OPEN, nullable=False, index=True
    )
    priority: Mapped[TaskPriority] = mapped_column(
        Enum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    assignee: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    related_type: Mapped[Optional[RelatedEntityType]] = mapped_column(
        Enum(RelatedEntityType), nullable=True
    )
    related_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Task id={self.id} title={self.title!r} status={self.status}>"
