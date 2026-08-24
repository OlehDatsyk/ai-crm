"""Reports: aggregated analytics across leads, pipeline, tasks, and customers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.customer import Customer
from app.models.deal import Deal
from app.models.enums import CustomerStatus, DealStage, LeadSource, LeadStatus, TaskStatus
from app.models.lead import Lead
from app.models.task import Task
from app.templating import templates

router = APIRouter()


@router.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request, db: Session = Depends(get_db)):
    leads_by_status = {
        status: db.scalar(
            select(func.count()).select_from(Lead).where(Lead.status == status)
        )
        or 0
        for status in LeadStatus
    }
    leads_by_source = {
        source: db.scalar(
            select(func.count()).select_from(Lead).where(Lead.source == source)
        )
        or 0
        for source in LeadSource
    }

    deals_by_stage = {
        stage: db.scalar(
            select(func.count()).select_from(Deal).where(Deal.stage == stage)
        )
        or 0
        for stage in DealStage
    }
    value_by_stage = {
        stage: db.scalar(
            select(func.coalesce(func.sum(Deal.value), 0.0)).where(Deal.stage == stage)
        )
        or 0.0
        for stage in DealStage
    }

    total_pipeline_value = sum(value_by_stage.values())
    won_value = value_by_stage.get(DealStage.CLOSED_WON, 0.0)
    lost_value = value_by_stage.get(DealStage.CLOSED_LOST, 0.0)
    closed_total = won_value + lost_value
    win_rate = (won_value / closed_total * 100) if closed_total else 0.0

    customers_by_status = {
        status: db.scalar(
            select(func.count()).select_from(Customer).where(Customer.status == status)
        )
        or 0
        for status in CustomerStatus
    }
    total_lifetime_value = (
        db.scalar(select(func.coalesce(func.sum(Customer.lifetime_value), 0.0))) or 0.0
    )

    tasks_by_status = {
        status: db.scalar(
            select(func.count()).select_from(Task).where(Task.status == status)
        )
        or 0
        for status in TaskStatus
    }

    return templates.TemplateResponse(
        "reports.html",
        {
            "request": request,
            "leads_by_status": leads_by_status,
            "leads_by_source": leads_by_source,
            "deals_by_stage": deals_by_stage,
            "value_by_stage": value_by_stage,
            "total_pipeline_value": total_pipeline_value,
            "won_value": won_value,
            "lost_value": lost_value,
            "win_rate": win_rate,
            "customers_by_status": customers_by_status,
            "total_lifetime_value": total_lifetime_value,
            "tasks_by_status": tasks_by_status,
        },
    )
