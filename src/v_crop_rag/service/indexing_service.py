"""Background indexing of the dataset, started from the API, with a progress state the front can poll."""

from dataclasses import asdict, dataclass, field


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
