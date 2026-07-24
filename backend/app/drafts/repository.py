import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.drafts.models import DraftSession


class DraftRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, draft: DraftSession) -> DraftSession:
        self._session.add(draft)
        await self._session.commit()
        await self._session.refresh(draft)
        return draft

    async def get_by_id(self, draft_id: uuid.UUID) -> DraftSession | None:
        return await self._session.get(DraftSession, draft_id)

    async def save_changes(self, draft: DraftSession) -> DraftSession:
        await self._session.commit()
        await self._session.refresh(draft)
        return draft

    async def delete(self, draft: DraftSession) -> None:
        await self._session.delete(draft)
        await self._session.commit()
