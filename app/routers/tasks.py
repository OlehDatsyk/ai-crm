"""Tasks: HTML pages + JSON API."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import RelatedEntityType, TaskPriority, TaskStatus
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.crud import create_obj, delete_obj, get_or_404, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _task_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    due_date = clean("due_date")
    related_type = clean("related_type")
    related_id = clean("related_id")
    status = clean("status")
    priority = clean("priority")
    return {
        "title": clean("title") or "Untitled Task",
        "description": clean("description"),
        "status": TaskStatus(status) if status else TaskStatus.OPEN,
        "priority": TaskPriority(priority) if priority else TaskPriority.MEDIUM,
        "due_date": datetime.fromisoformat(due_date) if due_date else None,
        "assignee": clean("assignee"),
        "related_type": RelatedEntityType(related_type) if related_type else None,
        "related_id": int(related_id) if related_id else None,
    }


@router.get("/tasks", response_class=HTMLResponse)
def tasks_page(request: Request, status: str = "", db: Session = Depends(get_db)):
    stmt = select(Task).order_by(Task.due_date.is_(None), Task.due_date)
    if status:
        stmt = stmt.where(Task.status == TaskStatus(status))
    tasks = db.scalars(stmt).all()
    return templates.TemplateResponse(
        "tasks/list.html",
        {
            "request": request,
            "tasks": tasks,
            "status": status,
            "statuses": list(TaskStatus),
            "priorities": list(TaskPriority),
        },
    )


@router.get("/tasks/new", response_class=HTMLResponse)
def new_task_page(request: Request):
    return templates.TemplateResponse(
        "tasks/form.html",
        {
            "request": request,
            "task": None,
            "statuses": list(TaskStatus),
            "priorities": list(TaskPriority),
            "related_types": list(RelatedEntityType),
        },
    )


@router.get("/tasks/{task_id}/edit", response_class=HTMLResponse)
def edit_task_page(request: Request, task_id: int, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    return templates.TemplateResponse(
        "tasks/form.html",
        {
            "request": request,
            "task": task,
            "statuses": list(TaskStatus),
            "priorities": list(TaskPriority),
            "related_types": list(RelatedEntityType),
        },
    )


@router.post("/tasks/new")
async def create_task_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    create_obj(db, Task, _task_form_to_dict(form))
    return RedirectResponse(url="/tasks", status_code=303)


@router.post("/tasks/{task_id}/edit")
async def update_task_form(request: Request, task_id: int, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    form = await request.form()
    update_obj(db, task, _task_form_to_dict(form))
    return RedirectResponse(url="/tasks", status_code=303)


@router.post("/tasks/{task_id}/complete")
def complete_task_form(task_id: int, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    task.status = TaskStatus.COMPLETED
    db.commit()
    return RedirectResponse(url="/tasks", status_code=303)


@router.post("/tasks/{task_id}/delete")
def delete_task_form(task_id: int, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    delete_obj(db, task)
    return RedirectResponse(url="/tasks", status_code=303)


@api_router.get("", response_model=list[TaskRead])
def api_list_tasks(status: str = "", db: Session = Depends(get_db)):
    stmt = select(Task).order_by(Task.due_date.is_(None), Task.due_date)
    if status:
        stmt = stmt.where(Task.status == TaskStatus(status))
    return db.scalars(stmt).all()


@api_router.post("", response_model=TaskRead, status_code=201)
def api_create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    return create_obj(db, Task, payload.model_dump())


@api_router.get("/{task_id}", response_model=TaskRead)
def api_get_task(task_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Task, task_id)


@api_router.put("/{task_id}", response_model=TaskRead)
def api_update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    return update_obj(db, task, payload.model_dump(exclude_unset=True))


@api_router.delete("/{task_id}", status_code=204)
def api_delete_task(task_id: int, db: Session = Depends(get_db)):
    task = get_or_404(db, Task, task_id)
    delete_obj(db, task)
