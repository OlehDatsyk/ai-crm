"""Sales Pipeline (Deals): kanban board HTML page + JSON API + AI recommendations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.deal import Deal
from app.models.enums import DealStage, RelatedEntityType
from app.models.note import Note
from app.models.task import Task
from app.schemas.deal import DealCreate, DealRead, DealUpdate
from app.services.ai_service import AIServiceError, get_ai_service
from app.services.crud import create_obj, delete_obj, get_or_404, list_all, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/deals", tags=["deals"])


def _deal_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    company_id = clean("company_id")
    contact_id = clean("contact_id")
    customer_id = clean("customer_id")
    value = clean("value")
    probability = clean("probability")
    stage = clean("stage")
    return {
        "title": clean("title") or "Untitled Deal",
        "stage": DealStage(stage) if stage else DealStage.PROSPECTING,
        "value": float(value) if value else 0.0,
        "probability": int(probability) if probability else 10,
        "expected_close_date": clean("expected_close_date"),
        "notes": clean("notes"),
        "company_id": int(company_id) if company_id else None,
        "contact_id": int(contact_id) if contact_id else None,
        "customer_id": int(customer_id) if customer_id else None,
    }


def _deal_summary_text(deal: Deal) -> str:
    parts = [
        f"Deal: {deal.title}",
        f"Stage: {deal.stage.value}",
        f"Value: ${deal.value:,.2f}",
        f"Probability: {deal.probability}%",
    ]
    if deal.company:
        parts.append(f"Company: {deal.company.name}")
    if deal.contact:
        parts.append(f"Contact: {deal.contact.full_name}")
    if deal.expected_close_date:
        parts.append(f"Expected close date: {deal.expected_close_date}")
    if deal.notes:
        parts.append(f"Notes: {deal.notes}")
    return "\n".join(parts)


@router.get("/pipeline", response_class=HTMLResponse)
def pipeline_page(request: Request, db: Session = Depends(get_db)):
    deals = list_all(db, Deal, order_by=Deal.created_at.desc())
    stages = list(DealStage)
    board = {stage: [] for stage in stages}
    for deal in deals:
        board[deal.stage].append(deal)
    totals = {stage: sum(d.value for d in board[stage]) for stage in stages}
    return templates.TemplateResponse(
        "pipeline/board.html",
        {"request": request, "board": board, "stages": stages, "totals": totals},
    )


@router.get("/pipeline/new", response_class=HTMLResponse)
def new_deal_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        "pipeline/form.html",
        {
            "request": request,
            "deal": None,
            "companies": list_all(db, Company, order_by=Company.name),
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "customers": list_all(db, Customer, order_by=Customer.name),
            "stages": list(DealStage),
        },
    )


@router.get("/pipeline/{deal_id}", response_class=HTMLResponse)
def deal_detail_page(request: Request, deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    notes = db.scalars(
        select(Note)
        .where(Note.related_type == RelatedEntityType.DEAL, Note.related_id == deal_id)
        .order_by(Note.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .where(Task.related_type == RelatedEntityType.DEAL, Task.related_id == deal_id)
        .order_by(Task.due_date.is_(None), Task.due_date)
    ).all()
    return templates.TemplateResponse(
        "pipeline/detail.html",
        {"request": request, "deal": deal, "stages": list(DealStage), "notes": notes, "tasks": tasks},
    )


@router.get("/pipeline/{deal_id}/edit", response_class=HTMLResponse)
def edit_deal_page(request: Request, deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    return templates.TemplateResponse(
        "pipeline/form.html",
        {
            "request": request,
            "deal": deal,
            "companies": list_all(db, Company, order_by=Company.name),
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "customers": list_all(db, Customer, order_by=Customer.name),
            "stages": list(DealStage),
        },
    )


@router.post("/pipeline/new")
async def create_deal_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    deal = create_obj(db, Deal, _deal_form_to_dict(form))
    return RedirectResponse(url=f"/pipeline/{deal.id}", status_code=303)


@router.post("/pipeline/{deal_id}/edit")
async def update_deal_form(request: Request, deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    form = await request.form()
    update_obj(db, deal, _deal_form_to_dict(form))
    return RedirectResponse(url=f"/pipeline/{deal.id}", status_code=303)


@router.post("/pipeline/{deal_id}/delete")
def delete_deal_form(deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    delete_obj(db, deal)
    return RedirectResponse(url="/pipeline", status_code=303)


@router.post("/pipeline/{deal_id}/stage")
async def move_deal_stage(request: Request, deal_id: int, db: Session = Depends(get_db)):
    """Called via fetch() from the kanban board drag-and-drop UI."""
    deal = get_or_404(db, Deal, deal_id)
    payload = await request.json()
    new_stage = payload.get("stage")
    try:
        deal.stage = DealStage(new_stage)
    except ValueError:
        return JSONResponse({"ok": False, "error": "Invalid stage"}, status_code=400)
    db.commit()
    return JSONResponse({"ok": True, "stage": deal.stage.value})


@router.post("/pipeline/{deal_id}/recommend")
def recommend_deal_form(deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    ai = get_ai_service()
    try:
        recommendation = ai.sales_recommendations(_deal_summary_text(deal))
        deal.ai_recommendation = recommendation
        db.commit()
    except AIServiceError as exc:
        deal.ai_recommendation = f"⚠️ {exc}"
        db.commit()
    return RedirectResponse(url=f"/pipeline/{deal.id}", status_code=303)


@api_router.get("", response_model=list[DealRead])
def api_list_deals(stage: str = "", db: Session = Depends(get_db)):
    stmt = select(Deal).order_by(Deal.created_at.desc())
    if stage:
        stmt = stmt.where(Deal.stage == DealStage(stage))
    return db.scalars(stmt).all()


@api_router.post("", response_model=DealRead, status_code=201)
def api_create_deal(payload: DealCreate, db: Session = Depends(get_db)):
    return create_obj(db, Deal, payload.model_dump())


@api_router.get("/{deal_id}", response_model=DealRead)
def api_get_deal(deal_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Deal, deal_id)


@api_router.put("/{deal_id}", response_model=DealRead)
def api_update_deal(deal_id: int, payload: DealUpdate, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    return update_obj(db, deal, payload.model_dump(exclude_unset=True))


@api_router.delete("/{deal_id}", status_code=204)
def api_delete_deal(deal_id: int, db: Session = Depends(get_db)):
    deal = get_or_404(db, Deal, deal_id)
    delete_obj(db, deal)
