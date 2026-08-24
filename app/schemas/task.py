"""Task schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.enums import RelatedEntityType, TaskPriority, TaskStatus
from app.schemas.common import TimestampedRead


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.OPEN
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None
    assignee: Optional[str] = None
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    assignee: Optional[str] = None
    related_type: Optional[RelatedEntityType] = None
    related_id: Optional[int] = None


class TaskRead(TaskBase, TimestampedRead):
    pass
