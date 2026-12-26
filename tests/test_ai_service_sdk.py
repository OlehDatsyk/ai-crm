"""AIService through the real OpenAI SDK, HTTP served by a mock transport.

The other AI tests run without an API key, so they only see the fallback
messages; these are the tests that notice when the pinned SDK and the
Responses API calls disagree.
"""

from __future__ import annotations

import json

import httpx
from openai import OpenAI

from app.routers import ai as ai_router
from app.services.ai_service import AIService


def _response(text: str) -> dict:
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "status": "completed",
        "model": "gpt-4o-mini",
        "output": [
            {
                "type": "message",
                "id": "msg_1",
                "status": "completed",
                "role": "assistant",
                "content": [{"type": "output_text", "text": text, "annotations": []}],
            }
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
    }


def _service(text: str) -> tuple[AIService, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_response(text))

    service = AIService()
    service.settings = service.settings.model_copy(update={"openai_api_key": "sk-test"})
    service._client = OpenAI(  # swap in the mock transport
        api_key="sk-test",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        max_retries=0,
    )
    return service, requests


def test_draft_email_uses_the_responses_api(client, monkeypatch):
    service, requests = _service("Subject: Hello\n\nHi Ana, ...")
    monkeypatch.setattr(ai_router, "get_ai_service", lambda: service)

    response = client.post(
        "/api/ai/draft-email",
        json={"purpose": "Introduce our product", "recipient_name": "Ana", "tone": "friendly"},
    )

    assert response.status_code == 200
    assert response.json() == {"result": "Subject: Hello\n\nHi Ana, ...", "ai_enabled": True}
    assert requests[0].url.path == "/v1/responses"
    body = json.loads(requests[0].content)
    assert "Introduce our product" in body["input"]
    assert body["max_output_tokens"] == service.settings.openai_max_output_tokens


def test_summarize_lead_returns_model_text():
    service, _ = _service("  - Big opportunity\n- Next: call  ")

    assert service.summarize_lead("Acme, 50 seats") == "- Big opportunity\n- Next: call"
