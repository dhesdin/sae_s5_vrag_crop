from pathlib import Path

from v_crop_rag.ollama_client.base import BaseVLM, GenerationMetrics
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaWrapper


class OllamaVLM(BaseVLM):
    """Implement a VLM using Ollama"""

    def __init__(self, client: OllamaWrapper, model: str, temperature: float = 0.0, output_schema: dict | None = None) -> None:
        if not isinstance(model, str):
            raise TypeError("model must be a string")

        if model.strip() == "":
            raise ValueError("model is required")

        if isinstance(temperature, bool) or not isinstance(temperature, int | float):
            raise TypeError("temperature must be a number")

        if not 0 <= temperature <= 1:
            raise ValueError("temperature must be between 0 and 1")

        # JSON schema sent as Ollama "format": the answer is constrained to it (structured output)
        if output_schema is not None and not isinstance(output_schema, dict):
            raise TypeError("output_schema must be a dict or None")

        self._client = client
        self._model = model
        self._temperature = temperature
        self._output_schema = output_schema

    @property
    def temperature(self) -> float:
        """Temperature sent to Ollama with each generation (read only)."""
        return self._temperature

    async def generate_with_metrics(self, prompt: str, image: str | Path | bytes) -> tuple[str, GenerationMetrics]:
        if not isinstance(prompt, str):
            raise TypeError("prompt must be a string")

        if prompt.strip() == "":
            raise ValueError("prompt is required")

        if not isinstance(image, str | Path | bytes):
            raise TypeError("image must be a string or a path or bytes")

        # format only sent when a schema is set, so calls without schema stay unchanged
        extra = {} if self._output_schema is None else {"format": self._output_schema}
        result = await self._client.generate_with_image(
            model=self._model,
            prompt=prompt,
            image=image,
            options={"temperature": self._temperature},
            **extra,
        )
        metrics = GenerationMetrics(
            duration_s=None if result.total_duration is None else result.total_duration / 1_000_000_000,
            generated_tokens=result.eval_count,
            tokens_per_second=result.tokens_per_second,
        )
        return result.response, metrics

    async def generate(self, prompt: str, image: str | Path | bytes) -> str:
        text, _ = await self.generate_with_metrics(prompt=prompt, image=image)
        return text
