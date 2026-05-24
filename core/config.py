"""Runtime configuration loaded from environment."""
from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    api_key: str = os.getenv("OPENAI_API_KEY", "")
    base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    default_model: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    model_critic: str = os.getenv("MODEL_CRITIC", os.getenv("MODEL_NAME", "gpt-4o-mini"))
    model_cover: str = os.getenv("MODEL_COVER_LETTER", os.getenv("MODEL_NAME", "gpt-4o-mini"))
    max_concurrent: int = int(os.getenv("MAX_CONCURRENT_AGENTS", "5"))


settings = Settings()
