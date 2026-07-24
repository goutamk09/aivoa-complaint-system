import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.complaints.models import Complaint, ComplaintStatus


class ComplaintRepository:
    """Data access only — no business rules here, that's ComplaintService's job."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, complaint: Complaint) -> Complaint:
        self._session.add(complaint)
        await self._session.commit()
        await self._session.refresh(complaint)
        return complaint

    async def get_by_id(self, complaint_id: uuid.UUID) -> Complaint | None:
        return await self._session.get(Complaint, complaint_id)

    async def list_all(
        self,
        status: ComplaintStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Complaint]:
        stmt = select(Complaint).order_by(Complaint.created_at.desc()).limit(limit).offset(offset)
        if status is not None:
            stmt = stmt.where(Complaint.status == status)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, complaint: Complaint, changes: dict) -> Complaint:
        for field, value in changes.items():
            setattr(complaint, field, value)
        await self._session.commit()
        await self._session.refresh(complaint)
        return complaint

    async def find_by_batch_number(self, batch_number: str) -> list[Complaint]:
        stmt = select(Complaint).where(func.lower(Complaint.batch_number) == batch_number.lower())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def find_by_product_and_customer(
        self, product_name: str, customer_name: str, exclude_batch_number: str | None
    ) -> list[Complaint]:
        stmt = select(Complaint).where(
            func.lower(Complaint.product_name) == product_name.lower(),
            func.lower(Complaint.customer_name) == customer_name.lower(),
        )
        if exclude_batch_number:
            stmt = stmt.where(func.lower(Complaint.batch_number) != exclude_batch_number.lower())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
