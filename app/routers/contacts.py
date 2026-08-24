"""Contacts: HTML pages + JSON API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.enums import RelatedEntityType
from app.models.note import Note
from app.models.task import Task
from app.schemas.contact import ContactCreate, ContactRead, ContactUpdate
from app.services.crud import create_obj, delete_obj, get_or_404, list_all, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/contacts", tags=["contacts"])


def _contact_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    company_id = clean("company_id")
    return {
        "first_name": clean("first_name") or "Unnamed",
        "last_name": clean("last_name") or "Contact",
        "email": clean("email"),
        "phone": clean("phone"),
        "job_title": clean("job_title"),
        "department": clean("department"),
        "notes": clean("notes"),
        "company_id": int(company_id) if company_id else None,
    }


# ---------------------------------------------------------------------------
# HTML pages
# ---------------------------------------------------------------------------


@router.get("/contacts", response_class=HTMLResponse)
def contacts_page(request: Request, q: str = "", db: Session = Depends(get_db)):
    stmt = select(Contact).order_by(Contact.last_name, Contact.first_name)
    if q:
        stmt = stmt.where(
            (Contact.first_name.ilike(f"%{q}%")) | (Contact.last_name.ilike(f"%{q}%"))
        )
    contacts = db.scalars(stmt).all()
    return templates.TemplateResponse(
        "contacts/list.html", {"request": request, "contacts": contacts, "q": q}
    )


@router.get("/contacts/new", response_class=HTMLResponse)
def new_contact_page(request: Request, db: Session = Depends(get_db)):
    companies = list_all(db, Company, order_by=Company.name)
    return templates.TemplateResponse(
        "contacts/form.html",
        {"request": request, "contact": None, "companies": companies},
    )


@router.get("/contacts/{contact_id}", response_class=HTMLResponse)
def contact_detail_page(request: Request, contact_id: int, db: Session = Depends(get_db)):
    contact = get_or_404(db, Contact, contact_id)
    notes = db.scalars(
        select(Note)
        .where(Note.related_type == RelatedEntityType.CONTACT, Note.related_id == contact_id)
        .order_by(Note.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .where(Task.related_type == RelatedEntityType.CONTACT, Task.related_id == contact_id)
        .order_by(Task.due_date.is_(None), Task.due_date)
    ).all()
    return templates.TemplateResponse(
        "contacts/detail.html",
        {"request": request, "contact": contact, "notes": notes, "tasks": tasks},
    )


@router.get("/contacts/{contact_id}/edit", response_class=HTMLResponse)
def edit_contact_page(request: Request, contact_id: int, db: Session = Depends(get_db)):
    contact = get_or_404(db, Contact, contact_id)
    companies = list_all(db, Company, order_by=Company.name)
    return templates.TemplateResponse(
        "contacts/form.html",
        {"request": request, "contact": contact, "companies": companies},
    )


@router.post("/contacts/new")
async def create_contact_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    contact = create_obj(db, Contact, _contact_form_to_dict(form))
    return RedirectResponse(url=f"/contacts/{contact.id}", status_code=303)


@router.post("/contacts/{contact_id}/edit")
async def update_contact_form(
    request: Request, contact_id: int, db: Session = Depends(get_db)
):
    contact = get_or_404(db, Contact, contact_id)
    form = await request.form()
    update_obj(db, contact, _contact_form_to_dict(form))
    return RedirectResponse(url=f"/contacts/{contact.id}", status_code=303)


@router.post("/contacts/{contact_id}/delete")
def delete_contact_form(contact_id: int, db: Session = Depends(get_db)):
    contact = get_or_404(db, Contact, contact_id)
    delete_obj(db, contact)
    return RedirectResponse(url="/contacts", status_code=303)


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------


@api_router.get("", response_model=list[ContactRead])
def api_list_contacts(q: str = "", db: Session = Depends(get_db)):
    stmt = select(Contact).order_by(Contact.last_name, Contact.first_name)
    if q:
        stmt = stmt.where(
            (Contact.first_name.ilike(f"%{q}%")) | (Contact.last_name.ilike(f"%{q}%"))
        )
    return db.scalars(stmt).all()


@api_router.post("", response_model=ContactRead, status_code=201)
def api_create_contact(payload: ContactCreate, db: Session = Depends(get_db)):
    return create_obj(db, Contact, payload.model_dump())


@api_router.get("/{contact_id}", response_model=ContactRead)
def api_get_contact(contact_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Contact, contact_id)


@api_router.put("/{contact_id}", response_model=ContactRead)
def api_update_contact(
    contact_id: int, payload: ContactUpdate, db: Session = Depends(get_db)
):
    contact = get_or_404(db, Contact, contact_id)
    return update_obj(db, contact, payload.model_dump(exclude_unset=True))


@api_router.delete("/{contact_id}", status_code=204)
def api_delete_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = get_or_404(db, Contact, contact_id)
    delete_obj(db, contact)
