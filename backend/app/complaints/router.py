import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.complaints.models import ComplaintStatus
from app.complaints.repository import ComplaintRepository
from app.complaints.schemas import ComplaintCreate, ComplaintRead, ComplaintUpdate
from app.complaints.service import ComplaintService
from app.shared.db.session import get_db_session

router = APIRouter(prefix="/complaints", tags=["complaints"])


def get_complaint_service(session: AsyncSession = Depends(get_db_session)) -> ComplaintService:
    return ComplaintService(ComplaintRepository(session))


@router.post("", response_model=ComplaintRead, status_code=201)
async def create_complaint(
    payload: ComplaintCreate, service: ComplaintService = Depends(get_complaint_service)
) -> ComplaintRead:
    complaint = await service.create_complaint(payload)
    return ComplaintRead.model_validate(complaint)


@router.get("", response_model=list[ComplaintRead])
async def list_complaints(
    status: ComplaintStatus | None = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    service: ComplaintService = Depends(get_complaint_service),
) -> list[ComplaintRead]:
    complaints = await service.list_complaints(status=status, limit=limit, offset=offset)
    return [ComplaintRead.model_validate(c) for c in complaints]


@router.get("/{complaint_id}", response_model=ComplaintRead)
async def get_complaint(
    complaint_id: uuid.UUID, service: ComplaintService = Depends(get_complaint_service)
) -> ComplaintRead:
    complaint = await service.get_complaint(complaint_id)
    return ComplaintRead.model_validate(complaint)


@router.patch("/{complaint_id}", response_model=ComplaintRead)
async def update_complaint(
    complaint_id: uuid.UUID,
    payload: ComplaintUpdate,
    service: ComplaintService = Depends(get_complaint_service),
) -> ComplaintRead:
    complaint = await service.update_complaint(complaint_id, payload)
    return ComplaintRead.model_validate(complaint)
