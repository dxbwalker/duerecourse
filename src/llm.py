"""LLM provider abstractions. Three providers, one job each.

- claude_anthropic   — direct Anthropic API (reranking + fallback)
- claude_bedrock     — AWS Bedrock-hosted Claude (drafting)
- fireworks_classify — Fireworks AI (classification, JSON-mode)
"""

from __future__ import annotations

import json
import time
from typing import Any

import boto3
from botocore.exceptions import ClientError
import requests
from anthropic import Anthropic

from src.config import Config


# ─────────────────────────────────────────────────────────────────────────
# Anthropic — direct API
# ─────────────────────────────────────────────────────────────────────────

_anthropic_client: Anthropic | None = None


def _anthropic() -> Anthropic:
    global _anthropic_client
    if _anthropic_client is None:
        _anthropic_client = Anthropic(api_key=Config.load().anthropic_api_key)
    return _anthropic_client


def claude_anthropic(
    prompt: str,
    *,
    system: str | None = None,
    max_tokens: int = 1024,
    temperature: float = 0.0,
) -> str:
    """Single-shot Claude call via Anthropic. Returns the text content."""
    cfg = Config.load()
    msg = _anthropic().messages.create(
        model=cfg.anthropic_model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system or "You are a precise assistant.",
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text  # type: ignore[union-attr]


# ─────────────────────────────────────────────────────────────────────────
# AWS Bedrock — Claude on Bedrock (drafting)
# ─────────────────────────────────────────────────────────────────────────

_bedrock_runtime = None


def _bedrock():
    global _bedrock_runtime
    if _bedrock_runtime is None:
        cfg = Config.load()
        _bedrock_runtime = boto3.client("bedrock-runtime", region_name=cfg.aws_region)
    return _bedrock_runtime


def claude_bedrock(
    prompt: str,
    *,
    system: str | None = None,
    max_tokens: int = 2048,
    temperature: float = 0.2,
) -> str:
    """Single-shot Claude call via AWS Bedrock. Used for the drafting node."""
    cfg = Config.load()
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system or "You are a precise assistant.",
        "messages": [{"role": "user", "content": prompt}],
    }
    for attempt in range(6):
        try:
            resp = _bedrock().invoke_model(
                modelId=cfg.bedrock_model_id,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json",
            )
            payload = json.loads(resp["body"].read())
            return payload["content"][0]["text"]
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ThrottlingException" and attempt < 5:
                time.sleep(min(8.0, 1.5 * (2**attempt)))
                continue
            raise
    raise RuntimeError("Bedrock invoke exhausted retries")


# ─────────────────────────────────────────────────────────────────────────
# Fireworks AI — fast classifier
# ─────────────────────────────────────────────────────────────────────────


def fireworks_classify(
    prompt: str,
    *,
    system: str,
    json_schema: dict[str, Any] | None = None,
    max_tokens: int = 512,
    temperature: float = 0.0,
) -> dict[str, Any]:
    """Fireworks chat completion, JSON-mode. Returns parsed JSON.

    Used for the classifier node — fast, cheap, structured output.
    If `json_schema` is provided, asks the model to conform to it.
    """
    cfg = Config.load()
    payload: dict[str, Any] = {
        "model": cfg.fireworks_model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
    }
    if json_schema is not None:
        payload["response_format"] = {
            "type": "json_object",
            "schema": json_schema,
        }

    resp = requests.post(
        "https://api.fireworks.ai/inference/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {cfg.fireworks_api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return json.loads(content)


# ─────────────────────────────────────────────────────────────────────────
# Diagnostic helpers
# ─────────────────────────────────────────────────────────────────────────


def diag_anthropic() -> str:
    return claude_anthropic("Reply with the single word: OK", max_tokens=10)


def diag_bedrock() -> str:
    return claude_bedrock("Reply with the single word: OK", max_tokens=10)


def diag_fireworks() -> dict[str, Any]:
    return fireworks_classify(
        prompt='Reply with JSON: {"status": "ok"}',
        system="You return only valid JSON.",
        max_tokens=20,
    )


def diag_langsmith() -> str:
    """LangSmith diagnostic.

    Returns a status string. Three states:
      - "tracing disabled"  — LANGSMITH_TRACING is false (yellow row, not red)
      - raises              — tracing on but auth fails (red)
      - "project=<name>"    — tracing on, key valid, /info reachable (green)
    """
    import os as _os

    cfg = Config.load()
    if not cfg.langsmith_tracing:
        return "tracing disabled"
    if not _os.environ.get("LANGSMITH_API_KEY"):
        raise RuntimeError("LANGSMITH_API_KEY not set but tracing is enabled")

    from langsmith import Client  # type: ignore

    client = Client()
    _ = client.info  # /info requires auth — proves the key works
    return f"project={cfg.langsmith_project}"
