from typing import Optional, Protocol

from app.application.dto import GenerationJobDTO, JobStatus, UserDTO


class UserRepositoryPort(Protocol):
    async def get_or_create_by_telegram_id(self, telegram_id: int) -> UserDTO:
        ...


class JobRepositoryPort(Protocol):
    async def create(
        self,
        *,
        user_id: int,
        input_text: str,
        duration_sec: int,
        tokens_spent: int,
        status: JobStatus,
    ) -> GenerationJobDTO:
        ...

    async def claim_if_queued(self, job_id: int) -> Optional[GenerationJobDTO]:
        """Атомарно перевести задачу из queued в processing; вернуть DTO или None."""

    async def get_user_telegram_id(self, job_id: int) -> Optional[int]:
        ...

    async def set_job_status(self, job_id: int, status: JobStatus) -> bool:
        """Обновить статус; вернуть False если строка не найдена."""
