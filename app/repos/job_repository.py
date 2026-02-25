from typing import Optional

from sqlalchemy import update, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.generation_job import GenerationJob, GenerationStatus
from app.models.user import User
from app.repos.base import BaseRepository


class JobRepository(BaseRepository[GenerationJob]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, GenerationJob)

    async def get_user_telegram_id(self, job_id: int) -> Optional[int]:
        stmt = (
            select(User.telegram_id)
            .join(GenerationJob, GenerationJob.user_id == User.id)
            .where(GenerationJob.id == job_id)
        )
        return await self.session.scalar(stmt)

    async def create(self, **data) -> GenerationJob:
        job = GenerationJob(**data)
        await self.add(job)
        return job

    async def set_status(self, job_id: int, status: GenerationStatus) -> Optional[GenerationJob]:
        job = await self.get(job_id)
        if job is None:
            return None

        job.status = status
        return job

    async def claim(self, job_id: int) -> Optional[GenerationJob]:
        """
        Atomically claim a queued job for processing.
        Returns the job if it was successfully claimed, otherwise None.
        """
        stmt = (
            update(GenerationJob)
            .where(
                GenerationJob.id == job_id,
                GenerationJob.status == GenerationStatus.QUEUED,
            )
            .values(
                status=GenerationStatus.PROCESSING,
                started_at=func.now(),
            )
            .returning(GenerationJob)
        )

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()