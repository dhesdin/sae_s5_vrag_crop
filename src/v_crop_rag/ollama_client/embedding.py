from v_crop_rag.ollama_client.base import BaseEmbedding
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaWrapper


def _normalize_text(text: str) -> str:
    """Collapse every run of whitespace into a single space and trim both ends."""
    return " ".join(text.split())


class OllamaEmbedding(BaseEmbedding):
    """Implement a Embedging using Ollama"""

    def __init__(self, client: OllamaWrapper, model: str) -> None:
        if not isinstance(model, str):
            raise TypeError("model must be a string")

        if model.strip() == "":
            raise ValueError("model is required")

        self._client = client
        self._model = model

    async def embed(self, text: str) -> list[float]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")

        if text.strip() == "":
            raise ValueError("text is required")

        return await self._client.embed(model=self._model, text=_normalize_text(text))
