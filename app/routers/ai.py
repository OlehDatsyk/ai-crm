"""Cross-entity AI features: email drafting, follow-up suggestions, customer insights.

These endpoints are consumed via small fetch() calls from the UI (see
``app/static/js/ai.js``) so results can be shown without a full page
reload, and are also exposed as a plain JSON API for programmatic use.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import Company
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.deal import Deal
from app.models.enums import RelatedEntityType
from app.models.lead import Lead
from app.models.meeting import Meeting
from app.schemas.ai import (
    AIResponse,
    EmailDraftRequest,
    FollowupSuggestionRequest,
    FollowupSuggestionResponse,
)
from app.services.ai_service import AIServiceError, get_ai_service
from app.services.crud import get_or_404

router = APIRouter(prefix="/api/ai", tags=["ai"])

_ENTITY_MODELS = {
    RelatedEntityType.COMPANY: Company,
    RelatedEntityType.CONTACT: Contact,
    RelatedEntityType.CUSTOMER: Customer,
    RelatedEntityType.LEAD: Lead,
    RelatedEntityType.DEAL: Deal,
    RelatedEntityType.MEETING: Meeting,
}


def _entity_summary(db: Session, related_type: str, related_id: int) -> str:
    try:
        entity_type = RelatedEntityType(related_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Unknown related_type") from exc

    model = _ENTITY_MODELS[entity_type]
    obj = get_or_404(db, model, related_id)

    lines: list[str] = [f"Record type: {entity_type.value}"]
    for attr in (
        "title",
        "name",
        "first_name",
        "last_name",
        "status",
        "stage",
        "source",
        "value",
        "lifetime_value",
        "score",
        "industry",
        "job_title",
        "description",
        "notes",
        "agenda",
    ):
        value = getattr(obj, attr, None)
        if value is None or value == "":
            continue
        value = value.value if hasattr(value, "value") else value
        lines.append(f"{attr.replace('_', ' ').title()}: {value}")

    company = getattr(obj, "company", None)
    if company is not None:
        lines.append(f"Company: {company.name}")
    contact = getattr(obj, "contact", None)
    if contact is not None:
        lines.append(f"Contact: {contact.full_name}")

    return "\n".join(lines)


@router.post("/draft-email", response_model=AIResponse)
def draft_email(payload: EmailDraftRequest, db: Session = Depends(get_db)):
    ai = get_ai_service()
    context = payload.context or ""
    if payload.related_type and payload.related_id:
        context = f"{context}\n\n{_entity_summary(db, payload.related_type, payload.related_id)}".strip()
    try:
        result = ai.draft_email(
            purpose=payload.purpose,
            recipient_name=payload.recipient_name,
            context=context,
            tone=payload.tone,
        )
        return AIResponse(result=result, ai_enabled=True)
    except AIServiceError as exc:
        return AIResponse(result=str(exc), ai_enabled=ai.enabled)


@router.post("/followups", response_model=FollowupSuggestionResponse)
def suggest_followups(payload: FollowupSuggestionRequest, db: Session = Depends(get_db)):
    ai = get_ai_service()
    summary = _entity_summary(db, payload.related_type, payload.related_id)
    if payload.extra_context:
        summary = f"{summary}\n\nAdditional context: {payload.extra_context}"
    try:
        raw = ai.suggest_followups(summary)
        suggestions = [
            line.strip(" -0123456789.\t")
            for line in raw.splitlines()
            if line.strip()
        ]
        return FollowupSuggestionResponse(suggestions=suggestions or [raw], ai_enabled=True)
    except AIServiceError as exc:
        return FollowupSuggestionResponse(suggestions=[str(exc)], ai_enabled=ai.enabled)


@router.post("/customer-insights/{customer_id}", response_model=AIResponse)
def customer_insights(customer_id: int, db: Session = Depends(get_db)):
    ai = get_ai_service()
    customer = get_or_404(db, Customer, customer_id)
    summary = (
        f"Name: {customer.name}\n"
        f"Status: {customer.status.value}\n"
        f"Lifetime value: ${customer.lifetime_value:,.2f}\n"
        f"Owner: {customer.owner or 'Unassigned'}\n"
        f"Notes: {customer.notes or 'None'}"
    )
    try:
        result = ai.customer_insights(summary)
        return AIResponse(result=result, ai_enabled=True)
    except AIServiceError as exc:
        return AIResponse(result=str(exc), ai_enabled=ai.enabled)
