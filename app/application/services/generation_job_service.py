from typing import Optional

from app.application.dto import GenerationJobDTO, JobStatus
from app.application.ports import JobRepositoryPort, JobQueuePort, UserRepositoryPort


class GenerationJobApplicationService:
    def __init__(
        self,
        *,
        jobs: JobRepositoryPort,
        users: UserRepositoryPort | None = None,
        queue: JobQueuePort | None = None,
    ):
        self._jobs = jobs
        self._users = users
        self._queue = queue

    async def create_queued_job(
        self,
        *,
        telegram_user_id: int,
        input_text: str,
        duration_sec: int,
        tokens_spent: int,
    ) -> GenerationJobDTO:
        if self._users is None:
            raise RuntimeError("UserRepositoryPort is required for create_queued_job")
        user = await self._users.get_or_create_by_telegram_id(telegram_user_id)
        return await self._jobs.create(
            user_id=user.id,
            input_text=input_text,
            duration_sec=duration_sec,
            tokens_spent=tokens_spent,
            status=JobStatus.queued,
        )

    async def enqueue_generation(self, job_id: int) -> None:
        if self._queue is None:
            raise RuntimeError("JobQueuePort is required for enqueue_generation")
        await self._queue.enqueue_generation(job_id)

    async def claim_job(self, job_id: int) -> Optional[GenerationJobDTO]:
        return await self._jobs.claim_if_queued(job_id)

    async def get_user_telegram_id_for_job(self, job_id: int) -> Optional[int]:
        return await self._jobs.get_user_telegram_id(job_id)

    async def mark_job_done(self, job_id: int) -> bool:
        return await self._jobs.set_job_status(job_id, JobStatus.done)

    async def mark_job_failed(self, job_id: int) -> bool:
        return await self._jobs.set_job_status(job_id, JobStatus.failed)
