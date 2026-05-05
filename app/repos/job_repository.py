from typing import Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto import GenerationJobDTO, JobStatus
from app.models.generation_job import GenerationJob, GenerationStatus
from app.repos.base import BaseRepository


def _orm_status(domain: JobStatus) -> GenerationStatus:
    return GenerationStatus(domain.value)


def _domain_status(orm: GenerationStatus) -> JobStatus:
    return JobStatus(orm.value)


def _job_to_dto(entity: GenerationJob) -> GenerationJobDTO:
    return GenerationJobDTO(
        id=entity.id,
        user_id=entity.user_id,
        input_text=entity.input_text,
        duration_sec=entity.duration_sec,
        tokens_spent=entity.tokens_spent,
        status=_domain_status(entity.status),
        created_at=entity.created_at,
    )


class SqlAlchemyJobRepository(BaseRepository[GenerationJob]):
    """Адаптер JobRepositoryPort."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, GenerationJob)

    async def get_user_telegram_id(self, job_id: int) -> Optional[int]:
        from app.models.user import User

        stmt = (
            select(User.telegram_id)
            .join(GenerationJob, GenerationJob.user_id == User.id)
            .where(GenerationJob.id == job_id)
        )
        return await self.session.scalar(stmt)

    async def create(
        self,
        *,
        user_id: int,
        input_text: str,
        duration_sec: int,
        tokens_spent: int,
        status: JobStatus,
    ) -> GenerationJobDTO:
        job = GenerationJob(
            user_id=user_id,
            input_text=input_text,
            duration_sec=duration_sec,
            tokens_spent=tokens_spent,
            status=_orm_status(status),
        )
        await self.add(job)
        await self.session.refresh(job)
        return _job_to_dto(job)

    async def claim_if_queued(self, job_id: int) -> Optional[GenerationJobDTO]:
        stmt = (
            update(GenerationJob)
            .where(
                GenerationJob.id == job_id,
                GenerationJob.status == GenerationStatus.queued,
            )
            .values(
                status=GenerationStatus.processing,
                started_at=func.now(),
            )
            .returning(GenerationJob)
        )

        result = await self.session.execute(stmt)
        row = result.scalars().one_or_none()
        if row is None:
            return None
        await self.session.refresh(row)
        return _job_to_dto(row)

    async def set_job_status(self, job_id: int, status: JobStatus) -> bool:
        job = await self.get(job_id)
        if job is None:
            return False
        job.status = _orm_status(status)
        await self.session.flush()
        return True
