"""
Application configuration — loaded from environment variables.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime settings with sensible defaults."""

    # Triage Engine connection
    triage_engine_url: str = "http://triage-engine:8001"

    # Service metadata
    service_name: str = "swift-triage-body-mapper"
    service_version: str = "1.0.0"

    # Defaults injected during session bootstrap
    default_sex: str = "male"
    default_age_group: str = "adult"

    model_config = {"env_prefix": "BODY_MAPPER_"}


settings = Settings()
