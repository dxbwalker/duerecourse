"""Environment-driven config. Loaded once, imported everywhere."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def _optional(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def _s3_bucket_name(raw: str) -> str:
    """Accept either `bucket` or `s3://bucket` in S3_BUCKET."""
    s = (raw or "").strip()
    if s.lower().startswith("s3://"):
        s = s[5:].split("/", 1)[0]
    return s


@dataclass(frozen=True)
class Config:
    # MongoDB
    mongodb_uri: str
    mongodb_db: str

    # Voyage AI
    voyage_api_key: str

    # Anthropic
    anthropic_api_key: str
    anthropic_model: str

    # AWS Bedrock
    aws_region: str
    bedrock_model_id: str

    # Fireworks
    fireworks_api_key: str
    fireworks_model: str

    # LangSmith
    langsmith_tracing: bool
    langsmith_project: str

    # Stretch
    elevenlabs_api_key: str
    elevenlabs_voice_id: str
    s3_bucket: str
    s3_region: str

    @classmethod
    def load(cls) -> "Config":
        return cls(
            mongodb_uri=_required("MONGODB_URI"),
            mongodb_db=_optional("MONGODB_DB", "duerecourse"),
            voyage_api_key=_required("VOYAGE_API_KEY"),
            anthropic_api_key=_required("ANTHROPIC_API_KEY"),
            anthropic_model=_optional("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
            aws_region=_optional("AWS_REGION", "us-east-1"),
            bedrock_model_id=_optional(
                "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"
            ),
            fireworks_api_key=_required("FIREWORKS_API_KEY"),
            fireworks_model=_optional(
                "FIREWORKS_MODEL", "accounts/fireworks/models/llama-v3p1-8b-instruct"
            ),
            langsmith_tracing=_optional("LANGSMITH_TRACING", "false").lower() == "true",
            langsmith_project=_optional("LANGSMITH_PROJECT", "duerecourse"),
            elevenlabs_api_key=_optional("ELEVENLABS_API_KEY"),
            elevenlabs_voice_id=_optional("ELEVENLABS_VOICE_ID"),
            s3_bucket=_s3_bucket_name(_optional("S3_BUCKET")),
            s3_region=_optional("S3_REGION", "us-east-1"),
        )


CONFIG = Config.load() if os.environ.get("MONGODB_URI") else None
"""Eagerly loaded if env is present. Tests/scripts can call Config.load() themselves."""
