import uuid

from app.complaints.models import Complaint, ComplaintStatus
from app.complaints.repository import ComplaintRepository
from app.complaints.schemas import ComplaintCreate, ComplaintUpdate
from app.core.exceptions import NotFoundError, ValidationFailedError

# The QMS lifecycle from the assignment's own spec: New -> Under Investigation ->
# Root Cause Identified -> CAPA Assigned -> Closed. We don't enforce moving through
# every step in order (a QA reviewer may legitimately skip straight to CAPA Assigned
# for a well-understood recurring issue) — the one rule we do enforce is that Closed
# is terminal, matching real QMS practice: a closed complaint is a filed regulatory
# record, not something you casually reopen with a form edit.
_TERMINAL_STATUSES = (ComplaintStatus.CLOSED,)


class ComplaintService:
    def __init__(self, repository: ComplaintRepository) -> None:
        self._repository = repository

    async def create_complaint(self, data: ComplaintCreate) -> Complaint:
        complaint = Complaint(**data.model_dump())
        return await self._repository.add(complaint)

    async def get_complaint(self, complaint_id: uuid.UUID) -> Complaint:
        complaint = await self._repository.get_by_id(complaint_id)
        if complaint is None:
            raise NotFoundError(f"Complaint {complaint_id} not found")
        return complaint

    async def list_complaints(
        self, status: ComplaintStatus | None, limit: int, offset: int
    ) -> list[Complaint]:
        return await self._repository.list_all(status=status, limit=limit, offset=offset)

    async def update_complaint(self, complaint_id: uuid.UUID, data: ComplaintUpdate) -> Complaint:
        complaint = await self.get_complaint(complaint_id)
        changes = data.model_dump(exclude_unset=True)

        new_status = changes.get("status")
        if (
            complaint.status in _TERMINAL_STATUSES
            and new_status is not None
            and new_status != complaint.status
        ):
            raise ValidationFailedError(
                f"Complaint is already {complaint.status.value} — closed complaints "
                "cannot be reopened via edit."
            )

        return await self._repository.update(complaint, changes)
