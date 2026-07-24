from pydantic import BaseModel

from app.complaints.models import Complaint
from app.complaints.repository import ComplaintRepository


class DuplicateMatch(BaseModel):
    complaint_id: str
    product_name: str
    batch_number: str
    customer_name: str
    status: str
    confidence: str  # "high" | "medium"
    reason: str

    @classmethod
    def from_complaint(cls, complaint: Complaint, confidence: str, reason: str) -> "DuplicateMatch":
        return cls(
            complaint_id=str(complaint.id),
            product_name=complaint.product_name,
            batch_number=complaint.batch_number,
            customer_name=complaint.customer_name,
            status=complaint.status.value,
            confidence=confidence,
            reason=reason,
        )


async def find_duplicates(
    repository: ComplaintRepository,
    product_name: str | None,
    batch_number: str | None,
    customer_name: str | None,
) -> list[DuplicateMatch]:
    """Deterministic duplicate detection, not LLM-based — on purpose.

    An exact batch-number match is an unambiguous, auditable signal: two complaint
    records referencing the same lot number are either genuinely the same event or a
    data-entry mistake, and a regulated QMS shouldn't leave that call to a probabilistic
    model when a simple, always-correct query answers it directly. A same
    product+customer match (different batch) is a weaker, "worth a human look" signal,
    surfaced at lower confidence rather than auto-flagged as duplicate.
    """
    matches: list[DuplicateMatch] = []
    seen_ids: set[str] = set()

    if batch_number:
        for complaint in await repository.find_by_batch_number(batch_number):
            matches.append(
                DuplicateMatch.from_complaint(
                    complaint,
                    confidence="high",
                    reason=f"Same batch number ({complaint.batch_number}) as an existing complaint.",
                )
            )
            seen_ids.add(str(complaint.id))

    if product_name and customer_name:
        for complaint in await repository.find_by_product_and_customer(
            product_name, customer_name, exclude_batch_number=batch_number
        ):
            if str(complaint.id) in seen_ids:
                continue
            matches.append(
                DuplicateMatch.from_complaint(
                    complaint,
                    confidence="medium",
                    reason=(
                        f"Same product and customer as an existing complaint "
                        f"(different batch: {complaint.batch_number}) — worth checking "
                        "whether this is a recurring or batch-wide issue."
                    ),
                )
            )
            seen_ids.add(str(complaint.id))

    return matches
