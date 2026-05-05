"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./market_data.db"

    # Logging
    LOG_LEVEL: str = "INFO"

    # Upload directory
    UPLOAD_DIR: Path = Path("./data/uploads")

    # App
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_TITLE: str = "Financial Market Data Cleaner ETL"
    APP_VERSION: str = "0.1.0"

    # ETL settings
    ETL_BATCH_SIZE: int = 5000
    ETL_MAX_ROWS_DEFAULT: int = 100_000


settings = Settings()