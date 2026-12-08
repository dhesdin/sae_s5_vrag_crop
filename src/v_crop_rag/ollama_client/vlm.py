from pathlib import Path

from v_crop_rag.ollama_client.base import BaseVLM
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaWrapper


class OllamaVLM(BaseVLM):
    """Implement a VLM using Ollama"""

    def __init__(self, client: OllamaWrapper, model: str, temperature: float = 0.0) -> None:
        if not isinstance(model, str):
            raise TypeError("model must be a string")

        if model.strip() == "":
            raise ValueError("model is required")

        if isinstance(temperature, bool) or not isinstance(temperature, int | float):
            raise TypeError("temperature must be a number")

        if not 0 <= temperature <= 1:
            raise ValueError("temperature must be between 0 and 1")

        self._client = client
        self._model = model
        self._temperature = temperature

    @property
    def temperature(self) -> float:
        """Temperature sent to Ollama with each generation (read only)."""
        return self._temperature

    async def generate(self, prompt: str, image: str | Path | bytes) -> str:
        if not isinstance(prompt, str):
            raise TypeError("prompt must be a string")

        if prompt.strip() == "":
            raise ValueError("prompt is required")

        if not isinstance(image, str | Path | bytes):
            raise TypeError("image must be a string or a path or bytes")

        result = await self._client.generate_with_image(
            model=self._model,
            prompt=prompt,
            image=image,
            options={"temperature": self._temperature},
        )
        return result.response
