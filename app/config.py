from pathlib import Path
from typing import Tuple

from dotenv import load_dotenv
import os

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / "env" / ".env"

# Load environment variables
load_dotenv(dotenv_path=ENV_PATH)


class Settings:
    """Application configuration."""

    # Пути
    BASE_DIR: Path = BASE_DIR
    LOG_DIR: Path = Path(os.getenv("LOG_DIR", BASE_DIR / "env" / "logs"))

    # === Core ===
    POSTGRES_DB: str | None = os.getenv("POSTGRES_DB")
    POSTGRES_USER: str | None = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD: str | None = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_HOST: str | None = os.getenv("POSTGRES_HOST")
    POSTGRES_PORT: int | None = int(os.getenv("POSTGRES_PORT", 5432))
    DATABASE_URL: str = f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

    REDIS_HOST: str | None = os.getenv("REDIS_HOST")
    REDIS_PORT: int | None = int(os.getenv("REDIS_PORT", 6379))
    REDIS_PASSWORD: str | None = os.getenv("REDIS_PASSWORD")
    REDIS_DB: int | None = int(os.getenv("REDIS_DB", 0))

    TELEGRAM_BOT_TOKEN: str | None = os.getenv("TELEGRAM_BOT_TOKEN")

    DEBUG: bool | None = os.getenv("DEBUG")

    # === Logging ===
    LOGGING_FORMAT: str = (
        "%(asctime)s [%(levelname)s:%(name)s] - %(message)s "
        "-> %(pathname)s, line %(lineno)d, in %(funcName)s"
    )

    def validate(self) -> None:
        """Validate required settings."""
        if not self.POSTGRES_DB:
            raise ValueError("RUNWAY_API_KEY is not set in environment variables")


settings = Settings()