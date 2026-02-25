from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional

from sqlalchemy import (
    Integer, String, DateTime, Enum, ForeignKey, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class GenerationStatus(str, PyEnum):
    queued = "queued"
    processing = "processing"
    done = "done"
    failed = "failed"


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    __table_args__ = (
        Index("idx_generation_jobs_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="generation_jobs"
    )


    input_text: Mapped[str] = mapped_column(String, nullable=False)
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=False)
    tokens_spent: Mapped[int] = mapped_column(Integer, nullable=False)

    status: Mapped[GenerationStatus] = mapped_column(
        Enum(GenerationStatus, name="generation_status_enum"),
        default=GenerationStatus.queued,
        nullable=False
    )

    # результат пайплайна
    result_video_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    logs: Mapped[List["GenerationLog"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan"
    )