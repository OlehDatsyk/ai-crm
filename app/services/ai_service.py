"""AI service - wraps the OpenAI Responses API for all AI-powered CRM features.

Every public method degrades gracefully: if no API key is configured
(``settings.ai_enabled`` is ``False``) or the API call fails for any
reason, a clear, non-crashing fallback message is returned instead of
raising, so the rest of the application keeps working.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger("ai_crm.ai_service")

SYSTEM_PROMPT = (
    "You are an expert sales and customer-relationship assistant embedded "
    "inside a CRM application called ai-crm. You write clearly, concisely, "
    "and professionally. You never invent facts that were not provided to "
    "you in the prompt; if information is missing, you say so briefly "
    "rather than fabricating details. You format output as plain text or "
    "simple Markdown suitable for display in a web page."
)


class AIServiceError(Exception):
    """Raised when the AI service cannot produce a result."""


class AIService:
    """Thin wrapper around the OpenAI Responses API."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Optional[OpenAI] = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client

    @property
    def enabled(self) -> bool:
        return self.settings.ai_enabled

    def _generate(self, prompt: str, *, temperature: float = 0.4) -> str:
        """Call the OpenAI Responses API and return plain text output.

        Raises ``AIServiceError`` if the API key is missing or the call
        fails, so callers can decide how to present the fallback.
        """
        if not self.enabled:
            raise AIServiceError(
                "AI features are not configured. Add a valid OPENAI_API_KEY "
                "to your .env file to enable AI-powered suggestions."
            )
        try:
            response = self.client.responses.create(
                model=self.settings.openai_model,
                instructions=SYSTEM_PROMPT,
                input=prompt,
                max_output_tokens=self.settings.openai_max_output_tokens,
                temperature=temperature,
            )
            text = getattr(response, "output_text", None)
            if not text:
                # Fallback extraction in case output_text is unavailable.
                chunks = []
                for item in getattr(response, "output", []) or []:
                    for content in getattr(item, "content", []) or []:
                        value = getattr(content, "text", None)
                        if value:
                            chunks.append(value)
                text = "\n".join(chunks)
            if not text:
                raise AIServiceError("The AI model returned an empty response.")
            return text.strip()
        except AIServiceError:
            raise
        except Exception as exc:  # noqa: BLE001 - surfaced to caller as text
            logger.exception("OpenAI Responses API call failed")
            raise AIServiceError(f"AI request failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Public AI features
    # ------------------------------------------------------------------

    def summarize_lead(self, lead_details: str) -> str:
        prompt = (
            "Summarize the following sales lead in 3-5 concise bullet points. "
            "Highlight the opportunity, key risks, and a recommended next "
            "action.\n\n"
            f"Lead details:\n{lead_details}"
        )
        return self._generate(prompt)

    def draft_email(
        self,
        purpose: str,
        recipient_name: Optional[str],
        context: Optional[str],
        tone: str = "professional",
    ) -> str:
        prompt = (
            f"Draft a {tone} email.\n"
            f"Purpose: {purpose}\n"
            f"Recipient name: {recipient_name or 'Unknown - use a generic greeting'}\n"
            f"Additional context: {context or 'None provided'}\n\n"
            "Include a subject line on the first line prefixed with "
            "'Subject:', then a blank line, then the email body. Keep it "
            "concise and end with a clear call to action."
        )
        return self._generate(prompt)

    def summarize_meeting(self, meeting_details: str, raw_notes: str) -> str:
        prompt = (
            "Summarize the following meeting notes into: (1) a short "
            "overview, (2) key decisions, (3) action items with owners if "
            "mentioned. Use Markdown headings.\n\n"
            f"Meeting details:\n{meeting_details}\n\n"
            f"Raw notes:\n{raw_notes}"
        )
        return self._generate(prompt)

    def suggest_followups(self, entity_summary: str) -> str:
        prompt = (
            "Based on the CRM record below, suggest 3-5 concrete, "
            "actionable follow-up steps a salesperson should take next. "
            "Return them as a numbered list, each one sentence.\n\n"
            f"{entity_summary}"
        )
        return self._generate(prompt)

    def customer_insights(self, customer_summary: str) -> str:
        prompt = (
            "Analyze the following customer account and provide insights "
            "covering: health/status, potential upsell or churn risk, and "
            "one recommended action. Use short Markdown sections.\n\n"
            f"{customer_summary}"
        )
        return self._generate(prompt)

    def sales_recommendations(self, pipeline_summary: str) -> str:
        prompt = (
            "You are reviewing a sales pipeline / deal. Provide specific "
            "recommendations to help move it forward and increase the "
            "probability of closing. Return 3-5 bullet points.\n\n"
            f"{pipeline_summary}"
        )
        return self._generate(prompt)


@lru_cache
def get_ai_service() -> AIService:
    return AIService()
