from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.config import settings


class JobQueueService:
    """Service responsible for enqueueing background generation jobs."""

    def __init__(self, redis: ArqRedis):
        self.redis = redis

    @classmethod
    async def create(cls) -> "JobQueueService":
        redis = await create_pool(
            RedisSettings(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
            )
        )
        return cls(redis)

    async def enqueue_generation(self, job_id: int) -> None:
        await self.redis.enqueue_job("run_generation", job_id)