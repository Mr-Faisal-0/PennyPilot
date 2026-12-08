"""Application configuration for PennyPilot."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Default configuration loaded from environment variables."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "pennypilot-dev-secret-change-in-prod")
    TOKEN_EXPIRY_SECONDS: int = int(os.environ.get("TOKEN_EXPIRY_SECONDS", "86400"))

    # Primary backend is MySQL per specification; sqlite can be selected for local/CI tests.
    DB_BACKEND: str = os.environ.get("DB_BACKEND", "mysql").lower()

    MYSQL_HOST: str = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT: int = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER: str = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE: str = os.environ.get("MYSQL_DATABASE", "pennypilot")

    SQLITE_PATH: str = os.environ.get(
        "SQLITE_PATH", str(BASE_DIR / "pennypilot_dev.db")
    )

    MODEL_PATH: str = str(BASE_DIR / "pennypilot" / "ml" / "model.json")
    SAMPLE_DATASET_PATH: str = str(BASE_DIR / "data" / "sample_1000_transactions.json")
    TRAINING_DATASET_PATH: str = str(BASE_DIR / "data" / "training_transactions.json")


class TestConfig(Config):
    """Configuration used during automated unit/API testing."""

    TESTING: bool = True
    DB_BACKEND: str = os.environ.get("TEST_DB_BACKEND", "sqlite").lower()
    SQLITE_PATH: str = ":memory:"
    SECRET_KEY: str = "pennypilot-test-secret"
