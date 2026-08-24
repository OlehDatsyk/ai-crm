"""Dashboard: high-level overview of the CRM."""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.deal import Deal
from app.models.enums import DealStage, LeadStatus, TaskStatus
from app.models.lead import Lead
from app.models.meeting import Meeting
from app.models.task import Task
from app.templating import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    total_companies = db.scalar(select(func.count()).select_from(Company)) or 0
    total_contacts = db.scalar(select(func.count()).select_from(Contact)) or 0
    total_customers = db.scalar(select(func.count()).select_from(Customer)) or 0
    total_leads = db.scalar(select(func.count()).select_from(Lead)) or 0

    open_deal_stages = [
        DealStage.PROSPECTING,
        DealStage.QUALIFICATION,
        DealStage.PROPOSAL,
        DealStage.NEGOTIATION,
    ]
    open_pipeline_value = (
        db.scalar(
            select(func.coalesce(func.sum(Deal.value), 0.0)).where(
                Deal.stage.in_(open_deal_stages)
            )
        )
        or 0.0
    )
    won_value = (
        db.scalar(
            select(func.coalesce(func.sum(Deal.value), 0.0)).where(
                Deal.stage == DealStage.CLOSED_WON
            )
        )
        or 0.0
    )

    open_tasks = db.scalar(
        select(func.count()).select_from(Task).where(Task.status != TaskStatus.COMPLETED)
    ) or 0

    now = datetime.utcnow()
    overdue_tasks = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(Task.status != TaskStatus.COMPLETED, Task.due_date.is_not(None), Task.due_date < now)
    ) or 0

    upcoming_meetings = db.scalars(
        select(Meeting)
        .where(Meeting.starts_at >= now, Meeting.starts_at <= now + timedelta(days=7))
        .order_by(Meeting.starts_at)
        .limit(5)
    ).all()

    recent_leads = db.scalars(
        select(Lead).order_by(Lead.created_at.desc()).limit(5)
    ).all()

    deals_by_stage = {
        stage: db.scalar(
            select(func.count()).select_from(Deal).where(Deal.stage == stage)
        )
        or 0
        for stage in DealStage
    }

    leads_by_status = {
        status: db.scalar(
            select(func.count()).select_from(Lead).where(Lead.status == status)
        )
        or 0
        for status in LeadStatus
    }

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "total_companies": total_companies,
            "total_contacts": total_contacts,
            "total_customers": total_customers,
            "total_leads": total_leads,
            "open_pipeline_value": open_pipeline_value,
            "won_value": won_value,
            "open_tasks": open_tasks,
            "overdue_tasks": overdue_tasks,
            "upcoming_meetings": upcoming_meetings,
            "recent_leads": recent_leads,
            "deals_by_stage": deals_by_stage,
            "leads_by_status": leads_by_status,
        },
    )
