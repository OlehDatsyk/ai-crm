"""Global search across companies, contacts, customers, leads, and deals."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.deal import Deal
from app.models.lead import Lead
from app.templating import templates

router = APIRouter()


@router.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = "", db: Session = Depends(get_db)):
    results = {
        "companies": [],
        "contacts": [],
        "customers": [],
        "leads": [],
        "deals": [],
    }

    if q and len(q.strip()) > 0:
        term = f"%{q.strip()}%"

        results["companies"] = db.scalars(
            select(Company).where(Company.name.ilike(term)).limit(20)
        ).all()

        results["contacts"] = db.scalars(
            select(Contact)
            .where(
                or_(
                    Contact.first_name.ilike(term),
                    Contact.last_name.ilike(term),
                    Contact.email.ilike(term),
                )
            )
            .limit(20)
        ).all()

        results["customers"] = db.scalars(
            select(Customer).where(Customer.name.ilike(term)).limit(20)
        ).all()

        results["leads"] = db.scalars(
            select(Lead).where(Lead.title.ilike(term)).limit(20)
        ).all()

        results["deals"] = db.scalars(
            select(Deal).where(Deal.title.ilike(term)).limit(20)
        ).all()

    total_results = sum(len(v) for v in results.values())

    return templates.TemplateResponse(
        "search.html",
        {"request": request, "q": q, "results": results, "total_results": total_results},
    )
