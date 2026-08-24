"""Small generic CRUD helpers shared by the API routers.

These are intentionally lightweight (no repository pattern, no extra
abstraction layers) to keep the codebase easy to navigate - a good fit
for a project meant to be read, refactored, and extended with Claude
Code in small, understandable steps.
"""

from __future__ import annotations

from typing import Any, Type, TypeVar

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base

ModelT = TypeVar("ModelT", bound=Base)


def get_or_404(db: Session, model: Type[ModelT], object_id: int) -> ModelT:
    obj = db.get(model, object_id)
    if obj is None:
        raise HTTPException(
            status_code=404, detail=f"{model.__name__} {object_id} not found"
        )
    return obj


def list_all(db: Session, model: Type[ModelT], *, order_by: Any = None) -> list[ModelT]:
    stmt = select(model)
    if order_by is not None:
        stmt = stmt.order_by(order_by)
    return list(db.scalars(stmt).all())


def create_obj(db: Session, model: Type[ModelT], data: dict) -> ModelT:
    obj = model(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def update_obj(db: Session, obj: ModelT, data: dict) -> ModelT:
    for key, value in data.items():
        if value is not None:
            setattr(obj, key, value)
    db.commit()
    db.refresh(obj)
    return obj


def delete_obj(db: Session, obj: ModelT) -> None:
    db.delete(obj)
    db.commit()
