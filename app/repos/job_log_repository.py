from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.generation_log import GenerationLog
from app.repos.base import BaseRepository


class JobLogRepository(BaseRepository[GenerationLog]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, GenerationLog)

    async def create(
        self,
        job_id: int,
        stage: str,
        status: str = "info",
        message: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> GenerationLog:
        log = GenerationLog(
            job_id=job_id,
            stage=stage,
            status=status,
            message=message,
            meta=meta,
        )
        await self.add(log)
        return log