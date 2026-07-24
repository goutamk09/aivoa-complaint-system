import enum

from sqlalchemy import Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db.base import Base
from app.shared.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ComplaintSeverity(str, enum.Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class ComplaintStatus(str, enum.Enum):
    NEW = "new"
    UNDER_INVESTIGATION = "under_investigation"
    ROOT_CAUSE_IDENTIFIED = "root_cause_identified"
    CAPA_ASSIGNED = "capa_assigned"
    CLOSED = "closed"


class Complaint(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A persisted, committed customer complaint record (the QMS 'source of truth' row).

    Draft/in-progress AI-assisted editing happens against draft_sessions (Phase 3) —
    nothing here exists until the user explicitly saves.
    """

    __tablename__ = "complaints"

    # --- Product / batch identification ---
    product_name: Mapped[str] = mapped_column(String(255))
    batch_number: Mapped[str] = mapped_column(String(100))
    strength: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # --- Customer / source ---
    customer_name: Mapped[str] = mapped_column(String(255))

    # --- Complaint content ---
    description: Mapped[str] = mapped_column(Text)
    affected_quantity: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # --- QMS classification ---
    severity: Mapped[ComplaintSeverity] = mapped_column(
        Enum(ComplaintSeverity, name="complaint_severity"), default=ComplaintSeverity.MINOR
    )
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus, name="complaint_status"), default=ComplaintStatus.NEW
    )
    priority: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # --- AI-generated risk assessment (Phase 4+) — nullable until an AI tool populates it ---
    ai_suggested_next_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
