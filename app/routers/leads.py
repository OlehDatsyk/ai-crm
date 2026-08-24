"""Leads: HTML pages + JSON API + AI summarization."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.enums import LeadSource, LeadStatus, RelatedEntityType
from app.models.lead import Lead
from app.models.note import Note
from app.models.task import Task
from app.schemas.lead import LeadCreate, LeadRead, LeadUpdate
from app.services.ai_service import AIServiceError, get_ai_service
from app.services.crud import create_obj, delete_obj, get_or_404, list_all, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/leads", tags=["leads"])


def _lead_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    contact_id = clean("contact_id")
    company_id = clean("company_id")
    score = clean("score")
    estimated_value = clean("estimated_value")
    status = clean("status")
    source = clean("source")
    return {
        "title": clean("title") or "Untitled Lead",
        "status": LeadStatus(status) if status else LeadStatus.NEW,
        "source": LeadSource(source) if source else LeadSource.OTHER,
        "score": int(score) if score else 0,
        "estimated_value": float(estimated_value) if estimated_value else None,
        "description": clean("description"),
        "contact_id": int(contact_id) if contact_id else None,
        "company_id": int(company_id) if company_id else None,
    }


def _lead_summary_text(lead: Lead) -> str:
    parts = [f"Title: {lead.title}", f"Status: {lead.status.value}", f"Source: {lead.source.value}"]
    if lead.company:
        parts.append(f"Company: {lead.company.name}")
    if lead.contact:
        parts.append(f"Contact: {lead.contact.full_name}")
    if lead.estimated_value:
        parts.append(f"Estimated value: ${lead.estimated_value:,.2f}")
    parts.append(f"Score: {lead.score}/100")
    if lead.description:
        parts.append(f"Description: {lead.description}")
    return "\n".join(parts)


@router.get("/leads", response_class=HTMLResponse)
def leads_page(request: Request, status: str = "", db: Session = Depends(get_db)):
    stmt = select(Lead).order_by(Lead.created_at.desc())
    if status:
        stmt = stmt.where(Lead.status == LeadStatus(status))
    leads = db.scalars(stmt).all()
    return templates.TemplateResponse(
        "leads/list.html",
        {
            "request": request,
            "leads": leads,
            "status": status,
            "statuses": list(LeadStatus),
        },
    )


@router.get("/leads/new", response_class=HTMLResponse)
def new_lead_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        "leads/form.html",
        {
            "request": request,
            "lead": None,
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "companies": list_all(db, Company, order_by=Company.name),
            "statuses": list(LeadStatus),
            "sources": list(LeadSource),
        },
    )


@router.get("/leads/{lead_id}", response_class=HTMLResponse)
def lead_detail_page(request: Request, lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    notes = db.scalars(
        select(Note)
        .where(Note.related_type == RelatedEntityType.LEAD, Note.related_id == lead_id)
        .order_by(Note.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .where(Task.related_type == RelatedEntityType.LEAD, Task.related_id == lead_id)
        .order_by(Task.due_date.is_(None), Task.due_date)
    ).all()
    return templates.TemplateResponse(
        "leads/detail.html",
        {"request": request, "lead": lead, "notes": notes, "tasks": tasks},
    )


@router.get("/leads/{lead_id}/edit", response_class=HTMLResponse)
def edit_lead_page(request: Request, lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    return templates.TemplateResponse(
        "leads/form.html",
        {
            "request": request,
            "lead": lead,
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "companies": list_all(db, Company, order_by=Company.name),
            "statuses": list(LeadStatus),
            "sources": list(LeadSource),
        },
    )


@router.post("/leads/new")
async def create_lead_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    lead = create_obj(db, Lead, _lead_form_to_dict(form))
    return RedirectResponse(url=f"/leads/{lead.id}", status_code=303)


@router.post("/leads/{lead_id}/edit")
async def update_lead_form(request: Request, lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    form = await request.form()
    update_obj(db, lead, _lead_form_to_dict(form))
    return RedirectResponse(url=f"/leads/{lead.id}", status_code=303)


@router.post("/leads/{lead_id}/delete")
def delete_lead_form(lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    delete_obj(db, lead)
    return RedirectResponse(url="/leads", status_code=303)


@router.post("/leads/{lead_id}/summarize")
def summarize_lead_form(lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    ai = get_ai_service()
    try:
        summary = ai.summarize_lead(_lead_summary_text(lead))
        lead.ai_summary = summary
        db.commit()
    except AIServiceError as exc:
        lead.ai_summary = f"⚠️ {exc}"
        db.commit()
    return RedirectResponse(url=f"/leads/{lead.id}", status_code=303)


@api_router.get("", response_model=list[LeadRead])
def api_list_leads(status: str = "", db: Session = Depends(get_db)):
    stmt = select(Lead).order_by(Lead.created_at.desc())
    if status:
        stmt = stmt.where(Lead.status == LeadStatus(status))
    return db.scalars(stmt).all()


@api_router.post("", response_model=LeadRead, status_code=201)
def api_create_lead(payload: LeadCreate, db: Session = Depends(get_db)):
    return create_obj(db, Lead, payload.model_dump())


@api_router.get("/{lead_id}", response_model=LeadRead)
def api_get_lead(lead_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Lead, lead_id)


@api_router.put("/{lead_id}", response_model=LeadRead)
def api_update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    return update_obj(db, lead, payload.model_dump(exclude_unset=True))


@api_router.delete("/{lead_id}", status_code=204)
def api_delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = get_or_404(db, Lead, lead_id)
    delete_obj(db, lead)
