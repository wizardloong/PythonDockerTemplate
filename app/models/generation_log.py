from datetime import datetime
from typing import Optional, Dict

from sqlalchemy import (
    Integer, String, Text, DateTime, ForeignKey, JSON, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class GenerationLog(Base):
    __tablename__ = "generation_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    job_id: Mapped[int] = mapped_column(
        ForeignKey("generation_jobs.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )

    job: Mapped["GenerationJob"] = relationship(
        back_populates="logs"
    )

    stage: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # ok / error / info
    message: Mapped[Optional[str]] = mapped_column(Text)
    meta: Mapped[Optional[Dict]] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )