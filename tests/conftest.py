"""Pytest bootstrapping — runs before test collection imports `src`."""

from __future__ import annotations

import os

# LangSmith multipart uploads often 403 on restricted keys; tracing is not under test here.
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"
