"""Customers: HTML pages + JSON API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.enums import CustomerStatus, RelatedEntityType
from app.models.note import Note
from app.models.task import Task
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services.crud import create_obj, delete_obj, get_or_404, list_all, update_obj
from app.templating import templates

router = APIRouter()
api_router = APIRouter(prefix="/api/customers", tags=["customers"])


def _customer_form_to_dict(form) -> dict:
    def clean(key: str):
        value = form.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    contact_id = clean("contact_id")
    company_id = clean("company_id")
    ltv = clean("lifetime_value")
    status = clean("status")
    return {
        "name": clean("name") or "Untitled Customer",
        "status": CustomerStatus(status) if status else CustomerStatus.ACTIVE,
        "lifetime_value": float(ltv) if ltv else 0.0,
        "owner": clean("owner"),
        "notes": clean("notes"),
        "contact_id": int(contact_id) if contact_id else None,
        "company_id": int(company_id) if company_id else None,
    }


@router.get("/customers", response_class=HTMLResponse)
def customers_page(request: Request, q: str = "", db: Session = Depends(get_db)):
    stmt = select(Customer).order_by(Customer.name)
    if q:
        stmt = stmt.where(Customer.name.ilike(f"%{q}%"))
    customers = db.scalars(stmt).all()
    return templates.TemplateResponse(
        "customers/list.html",
        {"request": request, "customers": customers, "q": q, "statuses": list(CustomerStatus)},
    )


@router.get("/customers/new", response_class=HTMLResponse)
def new_customer_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        "customers/form.html",
        {
            "request": request,
            "customer": None,
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "companies": list_all(db, Company, order_by=Company.name),
            "statuses": list(CustomerStatus),
        },
    )


@router.get("/customers/{customer_id}", response_class=HTMLResponse)
def customer_detail_page(request: Request, customer_id: int, db: Session = Depends(get_db)):
    customer = get_or_404(db, Customer, customer_id)
    notes = db.scalars(
        select(Note)
        .where(Note.related_type == RelatedEntityType.CUSTOMER, Note.related_id == customer_id)
        .order_by(Note.created_at.desc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .where(Task.related_type == RelatedEntityType.CUSTOMER, Task.related_id == customer_id)
        .order_by(Task.due_date.is_(None), Task.due_date)
    ).all()
    return templates.TemplateResponse(
        "customers/detail.html",
        {"request": request, "customer": customer, "notes": notes, "tasks": tasks},
    )


@router.get("/customers/{customer_id}/edit", response_class=HTMLResponse)
def edit_customer_page(request: Request, customer_id: int, db: Session = Depends(get_db)):
    customer = get_or_404(db, Customer, customer_id)
    return templates.TemplateResponse(
        "customers/form.html",
        {
            "request": request,
            "customer": customer,
            "contacts": list_all(db, Contact, order_by=Contact.last_name),
            "companies": list_all(db, Company, order_by=Company.name),
            "statuses": list(CustomerStatus),
        },
    )


@router.post("/customers/new")
async def create_customer_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    customer = create_obj(db, Customer, _customer_form_to_dict(form))
    return RedirectResponse(url=f"/customers/{customer.id}", status_code=303)


@router.post("/customers/{customer_id}/edit")
async def update_customer_form(
    request: Request, customer_id: int, db: Session = Depends(get_db)
):
    customer = get_or_404(db, Customer, customer_id)
    form = await request.form()
    update_obj(db, customer, _customer_form_to_dict(form))
    return RedirectResponse(url=f"/customers/{customer.id}", status_code=303)


@router.post("/customers/{customer_id}/delete")
def delete_customer_form(customer_id: int, db: Session = Depends(get_db)):
    customer = get_or_404(db, Customer, customer_id)
    delete_obj(db, customer)
    return RedirectResponse(url="/customers", status_code=303)


@api_router.get("", response_model=list[CustomerRead])
def api_list_customers(q: str = "", db: Session = Depends(get_db)):
    stmt = select(Customer).order_by(Customer.name)
    if q:
        stmt = stmt.where(Customer.name.ilike(f"%{q}%"))
    return db.scalars(stmt).all()


@api_router.post("", response_model=CustomerRead, status_code=201)
def api_create_customer(payload: CustomerCreate, db: Session = Depends(get_db)):
    return create_obj(db, Customer, payload.model_dump())


@api_router.get("/{customer_id}", response_model=CustomerRead)
def api_get_customer(customer_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Customer, customer_id)


@api_router.put("/{customer_id}", response_model=CustomerRead)
def api_update_customer(
    customer_id: int, payload: CustomerUpdate, db: Session = Depends(get_db)
):
    customer = get_or_404(db, Customer, customer_id)
    return update_obj(db, customer, payload.model_dump(exclude_unset=True))


@api_router.delete("/{customer_id}", status_code=204)
def api_delete_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = get_or_404(db, Customer, customer_id)
    delete_obj(db, customer)
