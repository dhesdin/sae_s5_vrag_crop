from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GenerationMetrics:
    """Measures of one generation, None when the model does not provide them."""

    duration_s: float | None = None  # inference time measured by the server, model loading included
    generated_tokens: int | None = None  # tokens of the answer
    tokens_per_second: float | None = None  # generation speed of the answer


class BaseVLM(ABC):
    """Common interface for VLM"""

    @abstractmethod
    async def generate(self, prompt: str, image: str | Path | bytes) -> str:
        """Generate a textual response from a prompt and an image"""
        raise NotImplementedError

    async def generate_with_metrics(self, prompt: str, image: str | Path | bytes) -> tuple[str, GenerationMetrics]:
        """Same as generate, and also return the measures of the generation.

        Default: no measure. A VLM able to measure its generations overrides this method.
        """
        return await self.generate(prompt=prompt, image=image), GenerationMetrics()


class BaseEmbedding(ABC):
    """common Interface for embedding models"""

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """transform a text in vectors"""
        raise NotImplementedError
