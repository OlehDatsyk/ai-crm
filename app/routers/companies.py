"""Companies: HTML pages + JSON API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.enums import RelatedEntityType
from app.models.note import Note
from app.models.task import Task
from app.schemas.company import CompanyCreate, CompanyRead, CompanyUpdate
from app.services.crud import create_obj, delete_obj, get_or_404, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/companies", tags=["companies"])


# ---------------------------------------------------------------------------
# HTML pages
# ---------------------------------------------------------------------------


@router.get("/companies", response_class=HTMLResponse)
def companies_page(request: Request, q: str = "", db: Session = Depends(get_db)):
    stmt = select(Company).order_by(Company.name)
    if q:
        stmt = stmt.where(Company.name.ilike(f"%{q}%"))
    companies = db.scalars(stmt).all()
    return templates.TemplateResponse(
        "companies/list.html",
        {"request": request, "companies": companies, "q": q},
    )


@router.get("/companies/new", response_class=HTMLResponse)
def new_company_page(request: Request):
    return templates.TemplateResponse(
        "companies/form.html", {"request": request, "company": None}
    )


@router.get("/companies/{company_id}", response_class=HTMLResponse)
def company_detail_page(request: Request, company_id: int, db: Session = Depends(get_db)):
    company = get_or_404(db, Company, company_id)
    notes = db.scalars(
        select(Note)
        .where(Note.related_type == RelatedEntityType.COMPANY, Note.related_id == company_id)
        .order_by(Note.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .where(Task.related_type == RelatedEntityType.COMPANY, Task.related_id == company_id)
        .order_by(Task.due_date.is_(None), Task.due_date)
    ).all()
    return templates.TemplateResponse(
        "companies/detail.html",
        {"request": request, "company": company, "notes": notes, "tasks": tasks},
    )


@router.get("/companies/{company_id}/edit", response_class=HTMLResponse)
def edit_company_page(request: Request, company_id: int, db: Session = Depends(get_db)):
    company = get_or_404(db, Company, company_id)
    return templates.TemplateResponse(
        "companies/form.html", {"request": request, "company": company}
    )


def _company_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    data = {
        "name": clean("name") or "Untitled Company",
        "industry": clean("industry"),
        "website": clean("website"),
        "phone": clean("phone"),
        "address": clean("address"),
        "city": clean("city"),
        "country": clean("country"),
        "description": clean("description"),
    }
    employee_count = clean("employee_count")
    data["employee_count"] = int(employee_count) if employee_count else None
    annual_revenue = clean("annual_revenue")
    data["annual_revenue"] = float(annual_revenue) if annual_revenue else None
    return data


@router.post("/companies/new")
async def create_company_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    company = create_obj(db, Company, _company_form_to_dict(form))
    return RedirectResponse(url=f"/companies/{company.id}", status_code=303)


@router.post("/companies/{company_id}/edit")
async def update_company_form(
    request: Request, company_id: int, db: Session = Depends(get_db)
):
    company = get_or_404(db, Company, company_id)
    form = await request.form()
    update_obj(db, company, _company_form_to_dict(form))
    return RedirectResponse(url=f"/companies/{company.id}", status_code=303)


@router.post("/companies/{company_id}/delete")
def delete_company_form(company_id: int, db: Session = Depends(get_db)):
    company = get_or_404(db, Company, company_id)
    delete_obj(db, company)
    return RedirectResponse(url="/companies", status_code=303)


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------


@api_router.get("", response_model=list[CompanyRead])
def api_list_companies(q: str = "", db: Session = Depends(get_db)):
    stmt = select(Company).order_by(Company.name)
    if q:
        stmt = stmt.where(Company.name.ilike(f"%{q}%"))
    return db.scalars(stmt).all()


@api_router.post("", response_model=CompanyRead, status_code=201)
def api_create_company(payload: CompanyCreate, db: Session = Depends(get_db)):
    return create_obj(db, Company, payload.model_dump())


@api_router.get("/{company_id}", response_model=CompanyRead)
def api_get_company(company_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Company, company_id)


@api_router.put("/{company_id}", response_model=CompanyRead)
def api_update_company(
    company_id: int, payload: CompanyUpdate, db: Session = Depends(get_db)
):
    company = get_or_404(db, Company, company_id)
    return update_obj(db, company, payload.model_dump(exclude_unset=True))


@api_router.delete("/{company_id}", status_code=204)
def api_delete_company(company_id: int, db: Session = Depends(get_db)):
    company = get_or_404(db, Company, company_id)
    delete_obj(db, company)
