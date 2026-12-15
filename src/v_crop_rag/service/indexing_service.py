"""Background indexing of the dataset, started from the API, with a progress state the front can poll."""

import asyncio
from dataclasses import asdict, dataclass, field
from pathlib import Path

from v_crop_rag.config import (
    EMBEDDING_MODEL,
    INDEXING_TIMEOUT_S,
    OLLAMA_URL,
    VLM_MODEL,
    VLM_NUM_PREDICT,
    VLM_TEMPERATURE,
    VLM_THINK,
)
from v_crop_rag.ollama_client.base import BaseEmbedding, BaseVLM
from v_crop_rag.ollama_client.embedding import OllamaEmbedding
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaConnectionError, OllamaModelNotFoundError, OllamaWrapper
from v_crop_rag.ollama_client.vlm import OllamaVLM
from v_crop_rag.service.core import index_dataset
from v_crop_rag.service.dataset_loader import list_dataset_images
from v_crop_rag.service.schemas import ImageDescription
from v_crop_rag.service.search_service import CHROMA_PATH, COLLECTION_NAME
from v_crop_rag.storage.base import BaseVectorIndex
from v_crop_rag.storage.chroma import ChromaVectorIndex


class IndexingAlreadyRunningError(Exception):
    """Raised when an indexing run is started while another one is still running."""


@dataclass
class IndexingState:
    """Progress of the indexing run, as returned by GET /indexing/ (same keys as the API contract)."""

    status: str = "idle"  # "idle" (never started), "running", "done" or "error"
    done: int = 0  # images processed so far: indexed + skipped + failed (the bar can reach 100 %)
    total: int = 0  # images in the dataset
    indexed: int = 0
    skipped: int = 0
    failed: list[dict] = field(default_factory=list)  # [{"image": name, "reason": why}]
    metrics: list[dict] = field(default_factory=list)  # [{"image", "duration_s", "generated_tokens", "tokens_per_second"}]
    error: str | None = None  # message shown to the user when status is "error"

    def update(self, progress: dict) -> None:
        """on_progress callback of index_dataset: copy the counts of the partial result."""
        self.indexed = len(progress["indexed"])
        self.skipped = len(progress["skipped"])
        self.failed = [{"image": name, "reason": reason} for name, reason in progress["failed"]]
        self.metrics = list(progress["metrics"])
        self.done = self.indexed + self.skipped + len(self.failed)

    def to_dict(self) -> dict:
        """State as a plain dict, ready to be sent as JSON."""
        return asdict(self)


async def run_indexing(
    state: IndexingState,
    image_paths: list[Path],
    vlm: BaseVLM,
    embedding: BaseEmbedding,
    index: BaseVectorIndex,
) -> None:
    """Index the images and keep state up to date: "running", then "done" or "error".

    Runs as a background task that nobody awaits, so it never raises: any error is stored
    in state.error, otherwise it would be lost and the state would stay "running" forever.
    """
    state.status = "running"
    state.total = len(image_paths)
    state.error = None

    try:
        await index_dataset(image_paths, vlm, embedding, index, on_progress=state.update)
    except OllamaConnectionError:
        state.status = "error"
        state.error = "Serveur Ollama injoignable"
        return
    except OllamaModelNotFoundError as e:
        state.status = "error"
        state.error = f"Modèle introuvable sur le serveur Ollama : {e.message}"
        return
    except Exception as e:  # background task: the error must end up in the state, not be lost
        state.status = "error"
        state.error = f"Erreur inattendue : {str(e)[:200]}"
        return

    state.status = "done"


def build_indexing_dependencies() -> tuple[OllamaVLM, OllamaEmbedding, ChromaVectorIndex]:
    """Build the real models and index used for indexing, from the configuration (.env)."""
    client = OllamaWrapper(base_url=OLLAMA_URL, timeout_s=INDEXING_TIMEOUT_S)
    vlm = OllamaVLM(
        client=client,
        model=VLM_MODEL,
        temperature=VLM_TEMPERATURE,
        output_schema=ImageDescription.model_json_schema(),
        think=VLM_THINK,
        num_predict=VLM_NUM_PREDICT,
    )
    embedding = OllamaEmbedding(client=client, model=EMBEDDING_MODEL)
    index = ChromaVectorIndex(path=CHROMA_PATH, collection_name=COLLECTION_NAME)
    return vlm, embedding, index


# one indexing run at a time for the whole backend: the state and task are kept at module level
_state = IndexingState()
_task: asyncio.Task | None = None


def get_indexing_state() -> dict:
    """Current progress, for GET /indexing/."""
    return _state.to_dict()


def start_indexing() -> None:
    """Start indexing the dataset in the background and return at once (for POST /indexing/).

    Must be called from async code (a running event loop), e.g. a FastAPI endpoint.

    Raises:
        IndexingAlreadyRunningError: If an indexing run is already in progress.
        FileNotFoundError: If the dataset folder does not exist.
    """
    global _state, _task

    if _state.status == "running":
        raise IndexingAlreadyRunningError("an indexing run is already in progress")

    image_paths = list_dataset_images()
    vlm, embedding, index = build_indexing_dependencies()

    # "running" is set NOW, not when the task starts: a second click arriving before
    # the task has run would otherwise still see "idle" and start a second run
    _state = IndexingState(status="running", total=len(image_paths))
    # keep a reference: asyncio only keeps weak references, a task nobody holds can be garbage collected
    _task = asyncio.create_task(run_indexing(_state, image_paths, vlm, embedding, index))
