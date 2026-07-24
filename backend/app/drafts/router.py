import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.complaints.duplicate_detection import DuplicateMatch
from app.complaints.repository import ComplaintRepository
from app.complaints.schemas import ComplaintRead
from app.drafts.repository import DraftRepository
from app.drafts.schemas import (
    CompletenessResult,
    DraftFieldsUpdate,
    DraftSessionRead,
    SendMessageRequest,
)
from app.drafts.service import DraftService
from app.shared.db.session import get_db_session

router = APIRouter(prefix="/drafts", tags=["drafts"])


def get_draft_service(session: AsyncSession = Depends(get_db_session)) -> DraftService:
    return DraftService(DraftRepository(session), ComplaintRepository(session))


@router.post("", response_model=DraftSessionRead, status_code=201)
async def create_draft(service: DraftService = Depends(get_draft_service)) -> DraftSessionRead:
    draft = await service.create_draft()
    return DraftSessionRead.model_validate(draft)


@router.get("/{draft_id}", response_model=DraftSessionRead)
async def get_draft(
    draft_id: uuid.UUID, service: DraftService = Depends(get_draft_service)
) -> DraftSessionRead:
    draft = await service.get_draft(draft_id)
    return DraftSessionRead.model_validate(draft)


@router.patch("/{draft_id}", response_model=DraftSessionRead)
async def update_draft_fields(
    draft_id: uuid.UUID,
    payload: DraftFieldsUpdate,
    service: DraftService = Depends(get_draft_service),
) -> DraftSessionRead:
    draft = await service.update_fields(draft_id, payload.model_dump(exclude_unset=True))
    return DraftSessionRead.model_validate(draft)


@router.post("/{draft_id}/messages", response_model=DraftSessionRead)
async def send_message(
    draft_id: uuid.UUID,
    payload: SendMessageRequest,
    service: DraftService = Depends(get_draft_service),
) -> DraftSessionRead:
    draft = await service.send_message(draft_id, payload.content)
    return DraftSessionRead.model_validate(draft)


@router.post("/{draft_id}/documents", response_model=DraftSessionRead)
async def upload_document(
    draft_id: uuid.UUID,
    file: UploadFile = File(...),
    service: DraftService = Depends(get_draft_service),
) -> DraftSessionRead:
    content = await file.read()
    draft = await service.process_document(
        draft_id, file.filename or "upload", content, file.content_type
    )
    return DraftSessionRead.model_validate(draft)


@router.get("/{draft_id}/completeness", response_model=CompletenessResult)
async def check_completeness(
    draft_id: uuid.UUID, service: DraftService = Depends(get_draft_service)
) -> CompletenessResult:
    result = await service.check_completeness(draft_id)
    return CompletenessResult(**result)


@router.get("/{draft_id}/duplicates", response_model=list[DuplicateMatch])
async def check_duplicates(
    draft_id: uuid.UUID, service: DraftService = Depends(get_draft_service)
) -> list[DuplicateMatch]:
    return await service.check_duplicates(draft_id)


@router.post("/{draft_id}/save", response_model=ComplaintRead, status_code=201)
async def save_draft(
    draft_id: uuid.UUID, service: DraftService = Depends(get_draft_service)
) -> ComplaintRead:
    complaint = await service.save_as_complaint(draft_id)
    return ComplaintRead.model_validate(complaint)
