import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.complaints.models import ComplaintSeverity, ComplaintStatus


class ComplaintCreate(BaseModel):
    product_name: str
    batch_number: str
    strength: str | None = None
    customer_name: str
    description: str
    affected_quantity: str | None = None
    severity: ComplaintSeverity = ComplaintSeverity.MINOR
    priority: int | None = None
    ai_suggested_next_action: str | None = None
    ai_reasoning: str | None = None


class ComplaintUpdate(BaseModel):
    """All fields optional — used for both manual edits and status transitions."""

    product_name: str | None = None
    batch_number: str | None = None
    strength: str | None = None
    customer_name: str | None = None
    description: str | None = None
    affected_quantity: str | None = None
    severity: ComplaintSeverity | None = None
    status: ComplaintStatus | None = None
    priority: int | None = None
    ai_suggested_next_action: str | None = None
    ai_reasoning: str | None = None


class ComplaintRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_name: str
    batch_number: str
    strength: str | None
    customer_name: str
    description: str
    affected_quantity: str | None
    severity: ComplaintSeverity
    status: ComplaintStatus
    priority: int | None
    ai_suggested_next_action: str | None
    ai_reasoning: str | None
    created_at: datetime
    updated_at: datetime
