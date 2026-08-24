"""Notes: HTML pages + JSON API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import RelatedEntityType
from app.models.note import Note
from app.schemas.note import NoteCreate, NoteRead, NoteUpdate
from app.services.crud import create_obj, delete_obj, get_or_404, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/notes", tags=["notes"])


def _note_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    related_type = clean("related_type")
    related_id = clean("related_id")
    return {
        "body": clean("body") or "",
        "author": clean("author"),
        "related_type": RelatedEntityType(related_type) if related_type else None,
        "related_id": int(related_id) if related_id else None,
    }


@router.get("/notes", response_class=HTMLResponse)
def notes_page(request: Request, db: Session = Depends(get_db)):
    notes = db.scalars(select(Note).order_by(Note.created_at.desc())).all()
    return templates.TemplateResponse(
        "notes/list.html",
        {"request": request, "notes": notes, "related_types": list(RelatedEntityType)},
    )


@router.post("/notes/new")
async def create_note_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    create_obj(db, Note, _note_form_to_dict(form))
    redirect_to = form.get("redirect_to") or "/notes"
    return RedirectResponse(url=redirect_to, status_code=303)


@router.post("/notes/{note_id}/delete")
async def delete_note_form(request: Request, note_id: int, db: Session = Depends(get_db)):
    note = get_or_404(db, Note, note_id)
    delete_obj(db, note)
    form = await request.form()
    redirect_to = form.get("redirect_to") or "/notes"
    return RedirectResponse(url=redirect_to, status_code=303)


@api_router.get("", response_model=list[NoteRead])
def api_list_notes(
    related_type: str = "", related_id: int | None = None, db: Session = Depends(get_db)
):
    stmt = select(Note).order_by(Note.created_at.desc())
    if related_type:
        stmt = stmt.where(Note.related_type == RelatedEntityType(related_type))
    if related_id is not None:
        stmt = stmt.where(Note.related_id == related_id)
    return db.scalars(stmt).all()


@api_router.post("", response_model=NoteRead, status_code=201)
def api_create_note(payload: NoteCreate, db: Session = Depends(get_db)):
    return create_obj(db, Note, payload.model_dump())


@api_router.get("/{note_id}", response_model=NoteRead)
def api_get_note(note_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Note, note_id)


@api_router.put("/{note_id}", response_model=NoteRead)
def api_update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)):
    note = get_or_404(db, Note, note_id)
    return update_obj(db, note, payload.model_dump(exclude_unset=True))


@api_router.delete("/{note_id}", status_code=204)
def api_delete_note(note_id: int, db: Session = Depends(get_db)):
    note = get_or_404(db, Note, note_id)
    delete_obj(db, note)
