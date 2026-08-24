"""Meetings: HTML pages + JSON API + AI meeting summaries."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import MeetingStatus, RelatedEntityType
from app.models.meeting import Meeting
from app.schemas.meeting import MeetingCreate, MeetingRead, MeetingUpdate
from app.services.ai_service import AIServiceError, get_ai_service
from app.services.crud import create_obj, delete_obj, get_or_404, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/meetings", tags=["meetings"])


def _meeting_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    starts_at = clean("starts_at")
    ends_at = clean("ends_at")
    related_type = clean("related_type")
    related_id = clean("related_id")
    status = clean("status")
    return {
        "title": clean("title") or "Untitled Meeting",
        "starts_at": datetime.fromisoformat(starts_at) if starts_at else datetime.utcnow(),
        "ends_at": datetime.fromisoformat(ends_at) if ends_at else None,
        "location": clean("location"),
        "attendees": clean("attendees"),
        "agenda": clean("agenda"),
        "notes": clean("notes"),
        "status": MeetingStatus(status) if status else MeetingStatus.SCHEDULED,
        "related_type": RelatedEntityType(related_type) if related_type else None,
        "related_id": int(related_id) if related_id else None,
    }


def _meeting_summary_context(meeting: Meeting) -> tuple[str, str]:
    details = (
        f"Title: {meeting.title}\n"
        f"When: {meeting.starts_at}\n"
        f"Location: {meeting.location or 'N/A'}\n"
        f"Attendees: {meeting.attendees or 'N/A'}\n"
        f"Agenda: {meeting.agenda or 'N/A'}"
    )
    return details, meeting.notes or "No notes were recorded."


@router.get("/meetings", response_class=HTMLResponse)
def meetings_page(request: Request, db: Session = Depends(get_db)):
    meetings = db.scalars(select(Meeting).order_by(Meeting.starts_at.desc())).all()
    return templates.TemplateResponse(
        "meetings/list.html", {"request": request, "meetings": meetings}
    )


@router.get("/meetings/new", response_class=HTMLResponse)
def new_meeting_page(request: Request):
    return templates.TemplateResponse(
        "meetings/form.html",
        {
            "request": request,
            "meeting": None,
            "statuses": list(MeetingStatus),
            "related_types": list(RelatedEntityType),
        },
    )


@router.get("/meetings/{meeting_id}", response_class=HTMLResponse)
def meeting_detail_page(request: Request, meeting_id: int, db: Session = Depends(get_db)):
    meeting = get_or_404(db, Meeting, meeting_id)
    return templates.TemplateResponse(
        "meetings/detail.html", {"request": request, "meeting": meeting}
    )


@router.get("/meetings/{meeting_id}/edit", response_class=HTMLResponse)
def edit_meeting_page(request: Request, meeting_id: int, db: Session = Depends(get_db)):
    meeting = get_or_404(db, Meeting, meeting_id)
    return templates.TemplateResponse(
        "meetings/form.html",
        {
            "request": request,
            "meeting": meeting,
            "statuses": list(MeetingStatus),
            "related_types": list(RelatedEntityType),
        },
    )


@router.post("/meetings/new")
async def create_meeting_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    meeting = create_obj(db, Meeting, _meeting_form_to_dict(form))
    return RedirectResponse(url=f"/meetings/{meeting.id}", status_code=303)


@router.post("/meetings/{meeting_id}/edit")
async def update_meeting_form(
    request: Request, meeting_id: int, db: Session = Depends(get_db)
):
    meeting = get_or_404(db, Meeting, meeting_id)
    form = await request.form()
    update_obj(db, meeting, _meeting_form_to_dict(form))
    return RedirectResponse(url=f"/meetings/{meeting.id}", status_code=303)


@router.post("/meetings/{meeting_id}/delete")
def delete_meeting_form(meeting_id: int, db: Session = Depends(get_db)):
    meeting = get_or_404(db, Meeting, meeting_id)
    delete_obj(db, meeting)
    return RedirectResponse(url="/meetings", status_code=303)


@router.post("/meetings/{meeting_id}/summarize")
def summarize_meeting_form(meeting_id: int, db: Session = Depends(get_db)):
    meeting = get_or_404(db, Meeting, meeting_id)
    ai = get_ai_service()
    details, notes = _meeting_summary_context(meeting)
    try:
        summary = ai.summarize_meeting(details, notes)
        meeting.ai_summary = summary
        db.commit()
    except AIServiceError as exc:
        meeting.ai_summary = f"⚠️ {exc}"
        db.commit()
    return RedirectResponse(url=f"/meetings/{meeting.id}", status_code=303)


@api_router.get("", response_model=list[MeetingRead])
def api_list_meetings(db: Session = Depends(get_db)):
    return db.scalars(select(Meeting).order_by(Meeting.starts_at.desc())).all()


@api_router.post("", response_model=MeetingRead, status_code=201)
def api_create_meeting(payload: MeetingCreate, db: Session = Depends(get_db)):
    return create_obj(db, Meeting, payload.model_dump())


@api_router.get("/{meeting_id}", response_model=MeetingRead)
def api_get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Meeting, meeting_id)


@api_router.put("/{meeting_id}", response_model=MeetingRead)
def api_update_meeting(
    meeting_id: int, payload: MeetingUpdate, db: Session = Depends(get_db)
):
    meeting = get_or_404(db, Meeting, meeting_id)
    return update_obj(db, meeting, payload.model_dump(exclude_unset=True))


@api_router.delete("/{meeting_id}", status_code=204)
def api_delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = get_or_404(db, Meeting, meeting_id)
    delete_obj(db, meeting)
