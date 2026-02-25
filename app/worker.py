import logging

from arq.worker import Worker
from arq.connections import RedisSettings

from app.config import settings
from app.storage.db import SessionFactory, LogSessionFactory
from app.repos.job_repository import JobRepository
from app.repos.job_log_repository import JobLogRepository
from app.models.generation_job import GenerationStatus

# (заглушки для будущего pipeline)
# from app.pipeline.pipeline import generate_video
# from app.pipeline.scene_generator import init_groq_client


logging.basicConfig(level=logging.INFO, format=settings.LOGGING_FORMAT)
logger = logging.getLogger("worker")


# ============================================================
# Независимое логирование этапов
# ============================================================
async def log(job_id: int, stage: str, status: str, message: str | None = None) -> None:
    """Log job stage in a separate DB transaction."""
    async with LogSessionFactory() as session:
        repo = JobLogRepository(session)
        await repo.create(job_id=job_id, stage=stage, status=status, message=message)
        await session.commit()


async def fake_long_task(text: str) -> str:
    await asyncio.sleep(3)
    return text.upper()


# ============================================================
# Основная задача воркера
# ============================================================
async def run_generation(ctx, job_id: int) -> None:
    await log(job_id, "worker_received", "ok")

    async with SessionFactory() as session:
        job_repo = JobRepository(session)

        job = await job_repo.claim(job_id)
        if not job:
            await log(job_id, "claim", "skipped", "already claimed")
            return

        await log(job_id, "claimed", "ok")

        try:
            telegram_id = await job_repo.get_user_telegram_id(job_id)

            result = await fake_long_task(job.input_text)

            job.status = GenerationStatus.COMPLETED
            await session.commit()

            await log(job_id, "completed", "ok")

        except Exception as e:
            job.status = GenerationStatus.FAILED
            await session.commit()

            await log(job_id, "failed", "error", str(e))
            logger.exception(f"Job {job_id} failed")
            raise


# ============================================================
# Настройки ARQ worker
# ============================================================
class WorkerSettings:
    functions = [run_generation]
    redis_settings = RedisSettings(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
    )


# ============================================================
# Entrypoint
# ============================================================
if __name__ == "__main__":
    logger.info("Worker started")

    Worker(
        functions=WorkerSettings.functions,
        redis_settings=WorkerSettings.redis_settings,
    ).run()