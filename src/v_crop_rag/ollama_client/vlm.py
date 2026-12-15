from pathlib import Path

from v_crop_rag.ollama_client.base import BaseVLM, GenerationMetrics
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaTruncatedResponseError, OllamaWrapper


class OllamaVLM(BaseVLM):
    """Implement a VLM using Ollama"""

    def __init__(
        self,
        client: OllamaWrapper,
        model: str,
        temperature: float = 0.0,
        output_schema: dict | None = None,
        think: bool | None = None,
        num_predict: int | None = None,
    ) -> None:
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

        # thinking mode ("think" of the Ollama API): None = not sent, the model default applies
        if think is not None and not isinstance(think, bool):
            raise TypeError("think must be a bool or None")

        # maximum number of tokens generated per answer ("num_predict" option of Ollama): None = not sent, no limit
        # but the context window. bool is refused: True is an int in Python and would be sent as 1
        if num_predict is not None and (isinstance(num_predict, bool) or not isinstance(num_predict, int)):
            raise TypeError("num_predict must be an integer or None")

        if num_predict is not None and num_predict < 1:
            raise ValueError("num_predict must be at least 1")

        self._client = client
        self._model = model
        self._temperature = temperature
        self._output_schema = output_schema
        self._think = think
        self._num_predict = num_predict

    @property
    def temperature(self) -> float:
        """Temperature sent to Ollama with each generation (read only)."""
        return self._temperature

    @property
    def think(self) -> bool | None:
        """Thinking mode sent to Ollama with each generation, None when not sent (read only)."""
        return self._think

    @property
    def num_predict(self) -> int | None:
        """Maximum number of tokens generated per answer, None when not sent (read only)."""
        return self._num_predict

    async def generate_with_metrics(self, prompt: str, image: str | Path | bytes) -> tuple[str, GenerationMetrics]:
        if not isinstance(prompt, str):
            raise TypeError("prompt must be a string")

        if prompt.strip() == "":
            raise ValueError("prompt is required")

        if not isinstance(image, str | Path | bytes):
            raise TypeError("image must be a string or a path or bytes")

        # format and think only sent when set, so calls without them stay unchanged
        extra = {}
        if self._output_schema is not None:
            extra["format"] = self._output_schema
        if self._think is not None:
            extra["think"] = self._think

        # num_predict is a generation option, like the temperature
        options = {"temperature": self._temperature}
        if self._num_predict is not None:
            options["num_predict"] = self._num_predict

        result = await self._client.generate_with_image(
            model=self._model,
            prompt=prompt,
            image=image,
            options=options,
            **extra,
        )

        # "length": Ollama stopped because num_predict or the context window was reached, the JSON is cut.
        # Clearer than the parsing error it would cause, and it tells why.
        if result.done_reason == "length":
            limit = "context window" if self._num_predict is None else f"num_predict ({self._num_predict}) or context window"
            raise OllamaTruncatedResponseError(
                f"answer cut after {result.eval_count} generated tokens (prompt: {result.prompt_eval_count} tokens): {limit} reached"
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
