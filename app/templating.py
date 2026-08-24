"""Jinja2 template engine configuration."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def format_datetime(value: datetime | None, fmt: str = "%b %d, %Y %I:%M %p") -> str:
    if value is None:
        return "-"
    return value.strftime(fmt)


def format_date(value, fmt: str = "%b %d, %Y") -> str:
    if value is None:
        return "-"
    return value.strftime(fmt)


def format_currency(value: float | None) -> str:
    if value is None:
        return "-"
    return f"${value:,.2f}"


def humanize_enum(value) -> str:
    if value is None:
        return "-"
    raw = value.value if hasattr(value, "value") else str(value)
    return raw.replace("_", " ").title()


templates.env.filters["datetime"] = format_datetime
templates.env.filters["dateonly"] = format_date
templates.env.filters["currency"] = format_currency
templates.env.filters["humanize"] = humanize_enum
templates.env.globals["now"] = datetime.utcnow
