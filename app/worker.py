import asyncio
import logging

from arq.worker import Worker
from arq.connections import RedisSettings

from app.config import settings
from app.application.services.generation_job_service import GenerationJobApplicationService
from app.repos.job_log_repository import JobLogRepository
from app.repos.job_repository import SqlAlchemyJobRepository
from app.storage.db import SessionFactory, LogSessionFactory

# (заглушки для будущего pipeline)
# from app.pipeline.pipeline import generate_video
# from app.pipeline.scene_generator import init_groq_client


logging.basicConfig(level=logging.INFO, format=settings.LOGGING_FORMAT)
logger = logging.getLogger("worker")


async def log(job_id: int, stage: str, status: str, message: str | None = None) -> None:
    """Log job stage in a separate DB transaction."""
    async with LogSessionFactory() as session:
        repo = JobLogRepository(session)
        await repo.create(job_id=job_id, stage=stage, status=status, message=message)
        await session.commit()


async def fake_long_task(text: str) -> str:
    await asyncio.sleep(3)
    return text.upper()


async def run_generation(ctx, job_id: int) -> None:
    await log(job_id, "worker_received", "ok")

    async with SessionFactory() as session:
        jobs = SqlAlchemyJobRepository(session)
        app = GenerationJobApplicationService(jobs=jobs)

        job = await app.claim_job(job_id)
        if job is None:
            await log(job_id, "claim", "skipped", "already claimed")
            return

        await log(job_id, "claimed", "ok")

        try:
            _ = await app.get_user_telegram_id_for_job(job_id)
            _result = await fake_long_task(job.input_text)
            ok = await app.mark_job_done(job_id)
            if not ok:
                raise RuntimeError("job row missing when marking done")
            await session.commit()

            await log(job_id, "completed", "ok")

        except Exception as e:
            await app.mark_job_failed(job_id)
            await session.commit()

            await log(job_id, "failed", "error", str(e))
            logger.exception("Job %s failed", job_id)
            raise


class WorkerSettings:
    functions = [run_generation]
    redis_settings = RedisSettings(
        host=settings.REDIS_HOST or "localhost",
        port=settings.REDIS_PORT,
        password=settings.REDIS_PASSWORD or None,
        database=settings.REDIS_DB or 0,
    )


if __name__ == "__main__":
    logger.info("Worker started")

    Worker(
        functions=WorkerSettings.functions,
        redis_settings=WorkerSettings.redis_settings,
    ).run()
