"""Calendar: unified view of tasks (with due dates) and meetings."""

from __future__ import annotations

import calendar as cal
from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.meeting import Meeting
from app.models.task import Task
from app.templating import templates

router = APIRouter()


@router.get("/calendar", response_class=HTMLResponse)
def calendar_page(
    request: Request,
    year: int | None = None,
    month: int | None = None,
    db: Session = Depends(get_db),
):
    today = date.today()
    year = year or today.year
    month = month or today.month

    first_weekday, days_in_month = cal.monthrange(year, month)
    # Python's calendar module starts weeks on Monday (0); shift to display Sun-Sat.
    leading_blanks = (first_weekday + 1) % 7

    tasks = db.scalars(select(Task).where(Task.due_date.is_not(None))).all()
    meetings = db.scalars(select(Meeting)).all()

    events_by_day: dict[int, dict[str, list]] = {
        day: {"tasks": [], "meetings": []} for day in range(1, days_in_month + 1)
    }
    for task in tasks:
        if task.due_date and task.due_date.year == year and task.due_date.month == month:
            events_by_day[task.due_date.day]["tasks"].append(task)
    for meeting in meetings:
        if meeting.starts_at.year == year and meeting.starts_at.month == month:
            events_by_day[meeting.starts_at.day]["meetings"].append(meeting)

    prev_month = month - 1 or 12
    prev_year = year - 1 if month == 1 else year
    next_month = month + 1 if month < 12 else 1
    next_year = year + 1 if month == 12 else year

    return templates.TemplateResponse(
        "calendar.html",
        {
            "request": request,
            "year": year,
            "month": month,
            "month_name": cal.month_name[month],
            "days_in_month": days_in_month,
            "leading_blanks": leading_blanks,
            "events_by_day": events_by_day,
            "today": today,
            "prev_year": prev_year,
            "prev_month": prev_month,
            "next_year": next_year,
            "next_month": next_month,
        },
    )
