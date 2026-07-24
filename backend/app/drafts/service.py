import uuid
from datetime import UTC, datetime

from app.complaints.models import Complaint, ComplaintSeverity
from app.complaints.repository import ComplaintRepository
from app.core.exceptions import NotFoundError, ValidationFailedError
from app.drafts.models import DraftSession
from app.drafts.repository import DraftRepository

REQUIRED_FIELDS_TO_SAVE = ("product_name", "batch_number", "customer_name", "description")


class DraftService:
    """Owns the draft-session lifecycle: create -> chat (Phase 4 fills this in with real
    AI extraction) -> save (commit into the real `complaints` table).

    Phase 3 intentionally ships `send_message` as a stub — it logs the user's message and
    replies with a placeholder, proving the chat round-trip end to end. Phase 4 replaces
    only the *inside* of `send_message`, not its signature or the API contract, so the
    frontend chat panel built now doesn't change when real AI lands.
    """

    def __init__(self, draft_repository: DraftRepository, complaint_repository: ComplaintRepository) -> None:
        self._drafts = draft_repository
        self._complaints = complaint_repository

    async def create_draft(self) -> DraftSession:
        return await self._drafts.add(DraftSession(chat_history=[]))

    async def get_draft(self, draft_id: uuid.UUID) -> DraftSession:
        draft = await self._drafts.get_by_id(draft_id)
        if draft is None:
            raise NotFoundError(f"Draft session {draft_id} not found")
        return draft

    async def update_fields(self, draft_id: uuid.UUID, changes: dict) -> DraftSession:
        """Apply a partial set of field changes to a draft — used both by manual form
        edits now and by the AI extraction/edit tools from Phase 4 onward, so there is
        exactly one code path that mutates draft fields."""
        draft = await self.get_draft(draft_id)
        for field, value in changes.items():
            setattr(draft, field, value)
        return await self._drafts.save_changes(draft)

    async def send_message(self, draft_id: uuid.UUID, content: str) -> DraftSession:
        draft = await self.get_draft(draft_id)

        now = datetime.now(UTC).isoformat()
        draft.chat_history = [
            *draft.chat_history,
            {"role": "user", "content": content, "at": now},
            {
                "role": "assistant",
                "content": (
                    "Got it — noted. Real AI extraction lands in Phase 4; for now, "
                    "please fill in the form fields on the left manually."
                ),
                "at": now,
            },
        ]
        return await self._drafts.save_changes(draft)

    async def save_as_complaint(self, draft_id: uuid.UUID) -> Complaint:
        draft = await self.get_draft(draft_id)

        missing = [f for f in REQUIRED_FIELDS_TO_SAVE if not getattr(draft, f)]
        if missing:
            raise ValidationFailedError(
                f"Cannot save — missing required field(s): {', '.join(missing)}"
            )

        complaint = Complaint(
            product_name=draft.product_name,
            batch_number=draft.batch_number,
            strength=draft.strength,
            customer_name=draft.customer_name,
            description=draft.description,
            affected_quantity=draft.affected_quantity,
            severity=draft.severity or ComplaintSeverity.MINOR,
            priority=draft.priority,
            ai_suggested_next_action=draft.ai_suggested_next_action,
            ai_reasoning=draft.ai_reasoning,
        )
        complaint = await self._complaints.add(complaint)
        await self._drafts.delete(draft)
        return complaint
