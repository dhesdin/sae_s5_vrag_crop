"""Background indexing of the dataset, started from the API, with a progress state the front can poll."""

from dataclasses import asdict, dataclass, field
from pathlib import Path

from v_crop_rag.ollama_client.base import BaseEmbedding, BaseVLM
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaConnectionError
from v_crop_rag.service.core import index_dataset
from v_crop_rag.storage.base import BaseVectorIndex


@dataclass
class IndexingState:
    """Progress of the indexing run, as returned by GET /indexing/ (same keys as the API contract)."""

    status: str = "idle"  # "idle" (never started), "running", "done" or "error"
    done: int = 0  # images processed so far: indexed + skipped + failed (the bar can reach 100 %)
    total: int = 0  # images in the dataset
    indexed: int = 0
    skipped: int = 0
    failed: list[dict] = field(default_factory=list)  # [{"image": name, "reason": why}]
    error: str | None = None  # message shown to the user when status is "error"

    def update(self, progress: dict) -> None:
        """on_progress callback of index_dataset: copy the counts of the partial result."""
        self.indexed = len(progress["indexed"])
        self.skipped = len(progress["skipped"])
        self.failed = [{"image": name, "reason": reason} for name, reason in progress["failed"]]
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
    except Exception as e:  # background task: the error must end up in the state, not be lost
        state.status = "error"
        state.error = f"Erreur inattendue : {str(e)[:200]}"
        return

    state.status = "done"
