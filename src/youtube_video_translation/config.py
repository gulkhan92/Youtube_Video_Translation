from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field


load_dotenv()


class Settings(BaseModel):
    artifacts_dir: Path = Field(default_factory=lambda: Path(os.getenv("ARTIFACTS_DIR", "artifacts")).resolve())
    whisper_model_size: str = Field(default_factory=lambda: os.getenv("WHISPER_MODEL_SIZE", "small"))
    xtts_model_name: str = Field(default_factory=lambda: os.getenv("XTTS_MODEL_NAME", "tts_models/multilingual/multi-dataset/xtts_v2"))
    hf_token: str | None = Field(default_factory=lambda: os.getenv("HF_TOKEN") or None)
    device: str = Field(default_factory=lambda: os.getenv("DEVICE", "auto"))
    compute_type: str = Field(default_factory=lambda: os.getenv("COMPUTE_TYPE", "float16"))


settings = Settings()

