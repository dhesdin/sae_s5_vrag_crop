"""Application configuration, read from environment variables (and from the .env file if present)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# config.py is in src/v_crop_rag/ -> parents[0]=v_crop_rag, parents[1]=src, parents[2]=repository root
ROOT_DIR = Path(__file__).resolve().parents[2]

# Load .env into the environment. If the file doesn't exist, nothing happens (no error).
# A variable already defined in the real environment is NOT overwritten by .env.
load_dotenv(ROOT_DIR / ".env")


def _env_seconds(name: str, default: str) -> float:
    """Read a duration in seconds from the environment: a positive number, otherwise the app stops at startup."""
    raw = os.getenv(name, default)
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} must be a number of seconds, got {raw!r}") from None
    if value <= 0:
        raise ValueError(f"{name} must be greater than 0, got {value}")
    return value


def _env_bool(name: str, default: str) -> bool:
    """Read true or false from the environment (case ignored), otherwise the app stops at startup."""
    raw = os.getenv(name, default).strip().lower()
    if raw not in ("true", "false"):
        raise ValueError(f"{name} must be true or false, got {raw!r}")
    return raw == "true"


# Second argument = default value, used when the variable is defined nowhere (e.g. GitHub CI)
OLLAMA_URL = os.getenv("VCROP_OLLAMA_URL", "http://10.22.28.190:11434")
VLM_MODEL = os.getenv("VCROP_VLM_MODEL", "qwen3-vl:8b-instruct")
EMBEDDING_MODEL = os.getenv("VCROP_EMBEDDING_MODEL", "embeddinggemma:latest")

# Generation temperature of the VLM: 0 = determinist (same image -> same description)
VLM_TEMPERATURE = float(os.getenv("VCROP_VLM_TEMPERATURE", "0"))

# Thinking mode of the VLM ("think" of the Ollama API): false = answer directly, true = reason first (slower).
# qwen3-vl:8b-instruct does not support thinking: Ollama refuses think=true with HTTP 400 (measured 15/12)
VLM_THINK = _env_bool("VCROP_VLM_THINK", "false")

# Time Ollama has to answer one request, beyond which OllamaTimeoutError is raised.
# Search: one embedding (~0.2 s, ~2 s for the first one). Indexing: one VLM call (~25 to 60 s, more than 60 s for the first one)
SEARCH_TIMEOUT_S = _env_seconds("VCROP_SEARCH_TIMEOUT_S", "10")
INDEXING_TIMEOUT_S = _env_seconds("VCROP_INDEXING_TIMEOUT_S", "300")


# ======== PARAMETERS ======== #
ELEMENTS_PER_IMAGE = 10
MAX_QUERY_LENGTH = 100
