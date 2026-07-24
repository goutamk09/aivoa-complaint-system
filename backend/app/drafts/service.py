import logging
import uuid
from datetime import UTC, datetime

from app.ai.completeness_checker import check_completeness
from app.ai.log_complaint_graph import EXTRACTABLE_FIELDS, run_log_complaint_graph
from app.complaints.duplicate_detection import DuplicateMatch, find_duplicates
from app.complaints.models import Complaint, ComplaintSeverity
from app.complaints.repository import ComplaintRepository
from app.core.exceptions import ExternalServiceError, NotFoundError, ValidationFailedError
from app.drafts.document_extraction import extract_text_from_upload
from app.drafts.models import DraftSession
from app.drafts.repository import DraftRepository

REQUIRED_FIELDS_TO_SAVE = ("product_name", "batch_number", "customer_name", "description")

logger = logging.getLogger("app.drafts")

FIELD_LABELS = {
    "product_name": "Product",
    "batch_number": "Batch number",
    "strength": "Strength",
    "customer_name": "Customer",
    "description": "Description",
    "affected_quantity": "Affected quantity",
}


def _build_assistant_reply(changed_fields: dict, risk: dict) -> str:
    if not changed_fields:
        return (
            "I couldn't find any complaint details in that message — could you include "
            "the product, batch number, customer, and what went wrong?"
        )

    field_lines = "; ".join(f"{FIELD_LABELS[k]}: {v}" for k, v in changed_fields.items())
    parts = [f"Got it — updated {field_lines}."]

    if risk.get("severity"):
        parts.append(
            f"Risk assessment: {risk['severity'].capitalize()} severity, priority "
            f"{risk.get('priority', '—')}. Suggested next action: "
            f"{risk.get('next_action', '—')}. ({risk.get('reasoning', '')})"
        )
    return " ".join(parts)


class DraftService:
    """Owns the draft-session lifecycle: create -> chat (LangGraph + Groq extraction and
    risk assessment, from Phase 4 on) -> save (commit into the real `complaints` table).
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
        return await self._extract_and_apply(draft, source_text=content, chat_user_label=content)

    async def process_document(
        self, draft_id: uuid.UUID, filename: str, content: bytes, content_type: str | None
    ) -> DraftSession:
        """Document Extraction tool: same extraction/merge/risk pipeline as chat, just
        fed from a parsed file instead of typed text. Errors from unsupported file types
        or unreadable PDFs propagate as 422s (ValidationFailedError) — a bad upload is a
        client error, not something to paper over with a friendly chat reply.
        """
        draft = await self.get_draft(draft_id)
        extracted_text = extract_text_from_upload(filename, content, content_type)
        return await self._extract_and_apply(
            draft, source_text=extracted_text, chat_user_label=f"📎 Uploaded document: {filename}"
        )

    async def _extract_and_apply(
        self, draft: DraftSession, source_text: str, chat_user_label: str
    ) -> DraftSession:
        """Shared core of the Log Complaint / Edit Complaint / Document Extraction
        tools: run the LangGraph extraction+risk pipeline over `source_text`, merge
        results into the draft, and log the turn. `chat_user_label` is what's shown as
        the "user" side of the conversation — the raw message for chat, or an upload
        marker for documents (we don't dump the full extracted document text into the
        visible chat history).
        """
        now = datetime.now(UTC).isoformat()
        existing_fields = {field: getattr(draft, field) for field in EXTRACTABLE_FIELDS}

        try:
            result = await run_log_complaint_graph(source_text, existing_fields)
        except ExternalServiceError as exc:
            logger.warning("LangGraph/Groq call failed for draft %s: %s", draft.id, exc)
            draft.chat_history = [
                *draft.chat_history,
                {"role": "user", "content": chat_user_label, "at": now},
                {
                    "role": "assistant",
                    "content": (
                        "Sorry — I couldn't reach the AI service just now. You can retry, "
                        "or fill in the fields on the left manually for now."
                    ),
                    "at": now,
                },
            ]
            return await self._drafts.save_changes(draft)

        changed_fields = {
            field: value
            for field, value in result["fields"].items()
            if value and value != existing_fields.get(field)
        }
        for field, value in changed_fields.items():
            setattr(draft, field, value)

        risk = result["risk"]
        try:
            draft.severity = ComplaintSeverity(risk["severity"])
        except (KeyError, ValueError):
            draft.severity = draft.severity or ComplaintSeverity.MINOR
        draft.priority = risk.get("priority") or draft.priority
        draft.ai_suggested_next_action = risk.get("next_action") or draft.ai_suggested_next_action
        draft.ai_reasoning = risk.get("reasoning") or draft.ai_reasoning

        assistant_reply = _build_assistant_reply(changed_fields, risk)
        draft.chat_history = [
            *draft.chat_history,
            {"role": "user", "content": chat_user_label, "at": now},
            {"role": "assistant", "content": assistant_reply, "at": now},
        ]
        return await self._drafts.save_changes(draft)

    async def check_completeness(self, draft_id: uuid.UUID) -> dict:
        """Bonus feature: Completeness Checker. Judges whether the draft's *content* —
        not just which fields are non-empty — is enough to start a real investigation.
        LLM-based on purpose: this is a judgment call about description quality, not a
        deterministic fact a database query could answer."""
        draft = await self.get_draft(draft_id)
        fields = {field: getattr(draft, field) for field in EXTRACTABLE_FIELDS}
        return await check_completeness(fields)

    async def check_duplicates(self, draft_id: uuid.UUID) -> list[DuplicateMatch]:
        """Bonus feature: Duplicate Complaint Detection against already-saved
        complaints. Deterministic, not LLM-based — see duplicate_detection.py for why."""
        draft = await self.get_draft(draft_id)
        return await find_duplicates(
            self._complaints, draft.product_name, draft.batch_number, draft.customer_name
        )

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
