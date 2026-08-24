"""ORM models package.

Importing this package registers every model on ``Base.metadata`` so
that ``Base.metadata.create_all()`` (used by ``init_db``) creates all
tables, and so relationship string references resolve correctly.
"""

from app.models.company import Company  # noqa: F401
from app.models.contact import Contact  # noqa: F401
from app.models.customer import Customer  # noqa: F401
from app.models.deal import Deal  # noqa: F401
from app.models.lead import Lead  # noqa: F401
from app.models.meeting import Meeting  # noqa: F401
from app.models.note import Note  # noqa: F401
from app.models.task import Task  # noqa: F401

__all__ = [
    "Company",
    "Contact",
    "Customer",
    "Deal",
    "Lead",
    "Meeting",
    "Note",
    "Task",
]
