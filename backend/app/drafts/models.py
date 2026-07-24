from sqlalchemy import JSON, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.complaints.models import ComplaintSeverity
from app.shared.db.base import Base
from app.shared.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class DraftSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An in-progress complaint the AI Co-Pilot is helping fill in.

    This is deliberately a *separate* table from `complaints`, not a `status='draft'`
    row in that table. The complaints table is the committed, audit-trailed QMS record —
    nothing should land there until a human clicks "Save Complaint". Everything the chat
    does before that point (extract, correct, re-extract) operates only on this row,
    which is safe to overwrite freely and never appears in complaint history/reporting.
    """

    __tablename__ = "draft_sessions"

    # --- Same domain fields as Complaint, all nullable — a draft starts out empty and
    # AI tools (Phase 4+) fill them in incrementally. ---
    product_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    batch_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    strength: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    affected_quantity: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Reuses the same Postgres enum type as Complaint.severity (name="complaint_severity")
    # rather than declaring a second one — one enum, two tables.
    severity: Mapped[ComplaintSeverity | None] = mapped_column(
        Enum(ComplaintSeverity, name="complaint_severity"), nullable=True
    )
    priority: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # --- AI risk assessment, same shape as on Complaint ---
    ai_suggested_next_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Conversation log: list[{"role": "user"|"assistant", "content": str, "at": iso str}] ---
    chat_history: Mapped[list] = mapped_column(JSON, default=list)
