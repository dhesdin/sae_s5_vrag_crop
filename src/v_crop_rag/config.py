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
    # "not value > 0" rather than "value <= 0": float("nan") passes "value <= 0" (every comparison with nan is False)
    if not value > 0:
        raise ValueError(f"{name} must be greater than 0, got {value}")
    return value


def _env_positive_int(name: str, default: str) -> int:
    """Read a whole number of at least 1 from the environment, otherwise the app stops at startup."""
    raw = os.getenv(name, default)
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be a whole number, got {raw!r}") from None
    if value < 1:
        raise ValueError(f"{name} must be at least 1, got {value}")
    return value


def _env_non_negative(name: str, default: str) -> float:
    """Read a number of at least 0 from the environment, otherwise the app stops at startup."""
    raw = os.getenv(name, default)
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} must be a number, got {raw!r}") from None
    # same nan trap as in _env_seconds; inf is refused too (it would put every named label first whatever its distance)
    if not 0 <= value < float("inf"):
        raise ValueError(f"{name} must be a finite number of at least 0, got {value}")
    return value


def _env_number_between(name: str, default: str, minimum: float, maximum: float) -> float:
    """Read a number between minimum and maximum (both included) from the environment, otherwise the app stops at startup."""
    raw = os.getenv(name, default)
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} must be a number, got {raw!r}") from None
    # written as "not ... <= ... <=" so that nan is refused too (every comparison with nan is False)
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}, got {value}")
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

# Maximum number of tokens the VLM may generate for one image ("num_predict" of Ollama). Safeguard against a
# repetition loop: the longest correct answer measured is 716 tokens (essai 12), a loop is cut at ~1 min 30
# instead of filling the context window. An answer cut this way skips the image (OllamaTruncatedResponseError)
VLM_NUM_PREDICT = _env_positive_int("VCROP_VLM_NUM_PREDICT", "1500")

# Time Ollama has to answer one request, beyond which OllamaTimeoutError is raised.
# Search: one embedding (~0.2 s, ~2 s for the first one). Indexing: one VLM call (~25 to 60 s, more than 60 s for the first one)
SEARCH_TIMEOUT_S = _env_seconds("VCROP_SEARCH_TIMEOUT_S", "10")
INDEXING_TIMEOUT_S = _env_seconds("VCROP_INDEXING_TIMEOUT_S", "300")


# ======== SEARCH HYPERPARAMETERS ======== #
# Chroma is asked for k * ELEMENTS_PER_IMAGE elements, then grouped by image, so that k distinct images come back
ELEMENTS_PER_IMAGE = _env_positive_int("VCROP_ELEMENTS_PER_IMAGE", "10")

# The query is cut to this number of characters before being embedded
MAX_QUERY_LENGTH = _env_positive_int("VCROP_MAX_QUERY_LENGTH", "100")

# Distance removed from an element whose label is named in the query (arbitrary value, not tuned).
# 0 = pure vector ranking; distances are between 0 and 2, so 0.1 moves an element ahead of close neighbours only
LABEL_BONUS = _env_non_negative("VCROP_LABEL_BONUS", "0.1")

# A search returns no image when even the closest element of the index has a lower similarity (cosine, -1 to 1).
# Nearest-neighbour search always finds something, even for "azerty qsdf": 0.60 rejected 96 % of the meaningless
# queries and kept 84 % of the valid ones (essai 16, embeddinggemma). -1 = no threshold
MIN_SIMILARITY = _env_number_between("VCROP_MIN_SIMILARITY", "0.6", -1.0, 1.0)
