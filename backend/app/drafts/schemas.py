import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.complaints.models import ComplaintSeverity


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    at: datetime


class SendMessageRequest(BaseModel):
    content: str


class DraftFieldsUpdate(BaseModel):
    """Manual edit of draft fields — same mechanism Phase 4/5's AI tools use internally
    when they extract or correct fields from a chat message or document."""

    product_name: str | None = None
    batch_number: str | None = None
    strength: str | None = None
    customer_name: str | None = None
    description: str | None = None
    affected_quantity: str | None = None
    severity: ComplaintSeverity | None = None
    priority: int | None = None
    ai_suggested_next_action: str | None = None
    ai_reasoning: str | None = None


class CompletenessResult(BaseModel):
    score: int
    missing_items: list[str]
    notes: str


class DraftSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_name: str | None
    batch_number: str | None
    strength: str | None
    customer_name: str | None
    description: str | None
    affected_quantity: str | None
    severity: ComplaintSeverity | None
    priority: int | None
    ai_suggested_next_action: str | None
    ai_reasoning: str | None
    chat_history: list[ChatMessage]
    created_at: datetime
    updated_at: datetime
