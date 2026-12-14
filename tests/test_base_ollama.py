import pytest

from v_crop_rag.ollama_client.base import BaseEmbedding, BaseVLM, GenerationMetrics


def test_base_vlm_cannot_be_instantiated():
    with pytest.raises(TypeError):
        BaseVLM()


def test_base_embedding_cannot_be_instantiated():
    with pytest.raises(TypeError):
        BaseEmbedding()


class TextOnlyVLM(BaseVLM):
    """A VLM that only implements generate, like the fake VLMs of the tests."""

    async def generate(self, prompt, image):
        return "une description"


# a VLM that cannot measure its generations still works with generate_with_metrics
@pytest.mark.asyncio
async def test_generate_with_metrics_defaults_to_empty_metrics():
    text, metrics = await TextOnlyVLM().generate_with_metrics(prompt="Décris", image=b"image")

    assert text == "une description"
    assert metrics == GenerationMetrics()
