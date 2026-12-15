from pathlib import Path
from unittest.mock import create_autospec

import pytest

from v_crop_rag.ollama_client.base import GenerationMetrics
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaGenerateResult, OllamaTruncatedResponseError, OllamaWrapper
from v_crop_rag.ollama_client.vlm import OllamaVLM


@pytest.mark.asyncio
async def test_generate_returns_vlm_response():
    client = create_autospec(OllamaWrapper, instance=True)

    client.generate_with_image.return_value = OllamaGenerateResult(response="Description de l'image")  # dont contact Ollama & return this response

    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    image = Path("image.jpg")

    result = await vlm.generate(prompt="Décris cette image", image=image)

    assert result == "Description de l'image"
    client.generate_with_image.assert_awaited_once_with(
        model="qwen3-vl:instruct", prompt="Décris cette image", image=image, options={"temperature": 0.0}
    )


def test_model_must_be_string():
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(TypeError):
        OllamaVLM(client=client, model=123)


def test_model_must_not_be_empty():
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(ValueError):
        OllamaVLM(client=client, model="   ")


@pytest.mark.asyncio
async def test_prompt_must_be_string():
    client = create_autospec(OllamaWrapper, instance=True)
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    with pytest.raises(TypeError):
        await vlm.generate(prompt=123, image=Path("Image.jpg"))


@pytest.mark.asyncio
async def test_prompt_must_not_be_empty():
    client = create_autospec(OllamaWrapper, instance=True)
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    with pytest.raises(ValueError):
        await vlm.generate(prompt="   ", image=Path("Image.jpg"))


@pytest.mark.asyncio
async def test_image_must_be_supported():
    client = create_autospec(OllamaWrapper, instance=True)
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    with pytest.raises(TypeError):
        await vlm.generate(prompt="Décris cette image", image=123)


@pytest.mark.asyncio
async def test_generate_sends_chosen_temperature():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="ok")
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", temperature=0.3)
    image = Path("image.jpg")

    await vlm.generate(prompt="Décris cette image", image=image)

    client.generate_with_image.assert_awaited_once_with(
        model="qwen3-vl:instruct", prompt="Décris cette image", image=image, options={"temperature": 0.3}
    )


def test_temperature_is_readable():
    client = create_autospec(OllamaWrapper, instance=True)
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", temperature=0.3)

    assert vlm.temperature == 0.3


@pytest.mark.parametrize("temperature", ["0.5", None, True])
def test_temperature_must_be_a_number(temperature):
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(TypeError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", temperature=temperature)


@pytest.mark.parametrize("temperature", [-0.1, 1.1, float("nan")])
def test_temperature_must_be_between_0_and_1(temperature):
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(ValueError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", temperature=temperature)


# the schema is sent to Ollama as "format" to constrain the answer (structured output)
@pytest.mark.asyncio
async def test_generate_sends_output_schema_as_format():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="{}")
    schema = {"type": "object", "properties": {"main_subject": {"type": "string"}}}
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", output_schema=schema)
    image = Path("image.jpg")

    await vlm.generate(prompt="Décris cette image", image=image)

    client.generate_with_image.assert_awaited_once_with(
        model="qwen3-vl:instruct", prompt="Décris cette image", image=image, options={"temperature": 0.0}, format=schema
    )


def test_output_schema_must_be_dict():
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(TypeError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", output_schema="json")


@pytest.mark.asyncio
async def test_generate_with_metrics_returns_text_and_ollama_measures():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(
        response="Description de l'image", total_duration=6_500_000_000, eval_count=120, eval_duration=4_000_000_000
    )
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    text, metrics = await vlm.generate_with_metrics(prompt="Décris cette image", image=Path("image.jpg"))

    assert text == "Description de l'image"
    assert metrics == GenerationMetrics(duration_s=6.5, generated_tokens=120, tokens_per_second=30.0)


# an Ollama answer without measures must still give the text, with empty metrics
@pytest.mark.asyncio
async def test_generate_with_metrics_without_measures_gives_empty_metrics():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="Description de l'image")
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    text, metrics = await vlm.generate_with_metrics(prompt="Décris cette image", image=Path("image.jpg"))

    assert text == "Description de l'image"
    assert metrics == GenerationMetrics()


# think is sent to Ollama only when chosen (None = model default)
@pytest.mark.asyncio
async def test_generate_sends_think_when_set():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="ok")
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", think=False)
    image = Path("image.jpg")

    await vlm.generate(prompt="Décris cette image", image=image)

    client.generate_with_image.assert_awaited_once_with(
        model="qwen3-vl:instruct", prompt="Décris cette image", image=image, options={"temperature": 0.0}, think=False
    )


def test_think_is_readable():
    client = create_autospec(OllamaWrapper, instance=True)
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", think=True)

    assert vlm.think is True


# "false" (a string) would be sent as is and refused by Ollama: checked before any call
@pytest.mark.parametrize("think", ["false", 0, 1])
def test_think_must_be_a_bool_or_none(think):
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(TypeError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", think=think)


# done_reason "length": the context window (or num_predict) was full, the JSON is cut
@pytest.mark.asyncio
async def test_truncated_answer_raises_truncated_response_error():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(
        response='{"main_subject": "un vélo", "detected_objects": [{"label": "ro', done_reason="length", prompt_eval_count=1600, eval_count=2496
    )
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    with pytest.raises(OllamaTruncatedResponseError, match="2496 generated tokens"):
        await vlm.generate(prompt="Décris cette image", image=Path("image.jpg"))


# num_predict is sent with the temperature in options, only when chosen (None = no limit but the context window)
@pytest.mark.asyncio
async def test_generate_sends_num_predict_when_set():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="ok")
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", num_predict=1500)
    image = Path("image.jpg")

    await vlm.generate(prompt="Décris cette image", image=image)

    client.generate_with_image.assert_awaited_once_with(
        model="qwen3-vl:instruct", prompt="Décris cette image", image=image, options={"temperature": 0.0, "num_predict": 1500}
    )


def test_num_predict_is_readable():
    client = create_autospec(OllamaWrapper, instance=True)

    assert OllamaVLM(client=client, model="qwen3-vl:instruct", num_predict=1500).num_predict == 1500
    assert OllamaVLM(client=client, model="qwen3-vl:instruct").num_predict is None


# True is an int in Python: it would be sent as num_predict=1 and cut every answer after 1 token
@pytest.mark.parametrize("num_predict", ["1500", 1500.0, True])
def test_num_predict_must_be_an_integer_or_none(num_predict):
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(TypeError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", num_predict=num_predict)


@pytest.mark.parametrize("num_predict", [0, -1])
def test_num_predict_must_be_at_least_1(num_predict):
    client = create_autospec(OllamaWrapper, instance=True)

    with pytest.raises(ValueError):
        OllamaVLM(client=client, model="qwen3-vl:instruct", num_predict=num_predict)


# an answer cut by num_predict names the limit, so the user knows which setting to raise
@pytest.mark.asyncio
async def test_answer_cut_by_num_predict_names_the_limit():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(
        response='{"main_subject": "un vélo", "detected_objects": [{"label": "ro', done_reason="length", prompt_eval_count=1600, eval_count=1500
    )
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct", num_predict=1500)

    with pytest.raises(OllamaTruncatedResponseError, match=r"1500 generated tokens .*num_predict \(1500\)"):
        await vlm.generate(prompt="Décris cette image", image=Path("image.jpg"))


@pytest.mark.asyncio
async def test_complete_answer_is_returned():
    client = create_autospec(OllamaWrapper, instance=True)
    client.generate_with_image.return_value = OllamaGenerateResult(response="{}", done_reason="stop")
    vlm = OllamaVLM(client=client, model="qwen3-vl:instruct")

    assert await vlm.generate(prompt="Décris cette image", image=Path("image.jpg")) == "{}"
