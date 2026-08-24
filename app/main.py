"""ai-crm - FastAPI application entrypoint.

Run with:
    uvicorn app.main:app --reload

Or simply:
    python -m app.main
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, get_settings
from app.database import init_db
from app.routers import (
    ai,
    calendar,
    companies,
    contacts,
    customers,
    dashboard,
    leads,
    meetings,
    notes,
    pipeline as pipeline_module,
    reports,
    search,
    tasks,
)
from app.templating import templates

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("ai_crm")

settings = get_settings()

app = FastAPI(
    title="ai-crm",
    description="An AI-powered CRM built with FastAPI, SQLAlchemy, and the OpenAI Responses API.",
    version="1.0.0",
)

app.mount(
    "/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static"
)


@app.on_event("startup")
def on_startup() -> None:
    logger.info("Starting %s (env=%s)", settings.app_name, settings.app_env)
    init_db()
    if not settings.ai_enabled:
        logger.warning(
            "OPENAI_API_KEY is not configured. AI features will show a "
            "friendly notice instead of generated content until you add "
            "a key to your .env file."
        )


# ---------------------------------------------------------------------------
# Routers - HTML pages
# ---------------------------------------------------------------------------
app.include_router(dashboard.router)
app.include_router(companies.router)
app.include_router(contacts.router)
app.include_router(customers.router)
app.include_router(leads.router)
app.include_router(pipeline_module.router)
app.include_router(tasks.router)
app.include_router(notes.router)
app.include_router(meetings.router)
app.include_router(calendar.router)
app.include_router(search.router)
app.include_router(reports.router)

# ---------------------------------------------------------------------------
# Routers - JSON API
# ---------------------------------------------------------------------------
app.include_router(companies.api_router)
app.include_router(contacts.api_router)
app.include_router(customers.api_router)
app.include_router(leads.api_router)
app.include_router(pipeline_module.api_router)
app.include_router(tasks.api_router)
app.include_router(notes.api_router)
app.include_router(meetings.api_router)
app.include_router(ai.router)


@app.get("/health", tags=["system"])
def health_check() -> dict:
    """Simple health check used by the startup scripts and monitoring."""
    return {"status": "ok", "app": settings.app_name, "ai_enabled": settings.ai_enabled}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 404 and "application/json" not in request.headers.get("accept", ""):
        return templates.TemplateResponse(
            "404.html", {"request": request, "detail": exc.detail}, status_code=404
        )
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_reload,
    )
