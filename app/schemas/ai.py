"""Schemas for AI-powered endpoints."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class AIResponse(BaseModel):
    """Generic wrapper returned by every AI endpoint."""

    result: str
    ai_enabled: bool = True


class EmailDraftRequest(BaseModel):
    purpose: str
    recipient_name: Optional[str] = None
    context: Optional[str] = None
    tone: str = "professional"
    related_type: Optional[str] = None
    related_id: Optional[int] = None


class FollowupSuggestionRequest(BaseModel):
    related_type: str
    related_id: int
    extra_context: Optional[str] = None


class FollowupSuggestionResponse(BaseModel):
    suggestions: List[str]
    ai_enabled: bool = True
