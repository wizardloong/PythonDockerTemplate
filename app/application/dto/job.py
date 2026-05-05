from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class JobStatus(str, Enum):
    """Доменный статус генерации; значения совпадают с generation_status_enum в БД."""

    queued = "queued"
    processing = "processing"
    done = "done"
    failed = "failed"


@dataclass(frozen=True, slots=True)
class GenerationJobDTO:
    id: int
    user_id: int
    input_text: str
    duration_sec: int
    tokens_spent: int
    status: JobStatus
    created_at: datetime | None
