from typing import Literal

from pydantic import BaseModel


class FailedImage(BaseModel):
    """Une image que le VLM n'a pas su décrire, avec la raison."""

    image: str
    reason: str


class IndexingStatus(BaseModel):
    """État de l'indexation en tâche de fond, renvoyé par GET et POST /indexing/.

    done compte toutes les images traitées (indexées, déjà présentes ou en échec),
    pour que la barre de progression puisse atteindre done == total.
    """

    status: Literal["idle", "running", "done", "error"]
    done: int
    total: int
    indexed: int
    skipped: int
    failed: list[FailedImage]
    error: str | None
