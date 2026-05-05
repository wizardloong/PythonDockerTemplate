from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.config import settings


class ArqJobQueue:
    """Реализация JobQueuePort поверх ARQ Redis."""

    def __init__(self, redis: ArqRedis):
        self._redis = redis

    @classmethod
    async def create(cls) -> "ArqJobQueue":
        redis = await create_pool(
            RedisSettings(
                host=settings.REDIS_HOST or "localhost",
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD or None,
                database=settings.REDIS_DB or 0,
            )
        )
        return cls(redis)

    async def enqueue_generation(self, job_id: int) -> None:
        await self._redis.enqueue_job("run_generation", job_id)

    async def close(self) -> None:
        await self._redis.close()
