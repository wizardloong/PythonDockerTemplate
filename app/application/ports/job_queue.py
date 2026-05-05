from typing import Protocol


class JobQueuePort(Protocol):
    async def enqueue_generation(self, job_id: int) -> None:
        ...
