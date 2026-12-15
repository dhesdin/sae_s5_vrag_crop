import httpx
import pytest

from v_crop_rag.ollama_client.ollama_wrapper_iut import (
    OllamaConnectionError,
    OllamaGenerateResult,
    OllamaHTTPError,
    OllamaModelNotFoundError,
    OllamaTimeoutError,
    OllamaWrapper,
)

URL = "http://ollama.test:11434"


def patch_request(monkeypatch, *, raises=None, status=200, json=None, text=None):
    """Replace httpx.AsyncClient.request: raise an httpx error, or return a fake response."""

    async def fake_request(self, method, url, **kwargs):
        if raises is not None:
            raise raises
        return httpx.Response(status, json=json, text=text, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx.AsyncClient, "request", fake_request)


@pytest.mark.asyncio
async def test_connection_refused_raises_connection_error(monkeypatch):
    patch_request(monkeypatch, raises=httpx.ConnectError("connection refused"))
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaConnectionError):
        await client.embed(model="embeddinggemma", text="un vélo")


# outside the IUT network the server address does not answer at all: connect timeout, not refusal
@pytest.mark.asyncio
async def test_connect_timeout_raises_connection_error(monkeypatch):
    patch_request(monkeypatch, raises=httpx.ConnectTimeout("connect timeout"))
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaConnectionError):
        await client.embed(model="embeddinggemma", text="un vélo")


@pytest.mark.asyncio
async def test_read_timeout_raises_timeout_error(monkeypatch):
    patch_request(monkeypatch, raises=httpx.ReadTimeout("read timeout"))
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaTimeoutError):
        await client.embed(model="embeddinggemma", text="un vélo")


@pytest.mark.asyncio
async def test_http_500_raises_http_error_with_ollama_message(monkeypatch):
    patch_request(monkeypatch, status=500, json={"error": "model requires more system memory"})
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaHTTPError) as exc_info:
        await client.embed(model="embeddinggemma", text="un vélo")

    assert exc_info.value.status_code == 500
    assert exc_info.value.message == "model requires more system memory"
    assert not isinstance(exc_info.value, OllamaModelNotFoundError)


@pytest.mark.asyncio
async def test_http_404_raises_model_not_found_error(monkeypatch):
    patch_request(monkeypatch, status=404, json={"error": "model 'inconnu' not found"})
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaModelNotFoundError) as exc_info:
        await client.embed(model="inconnu", text="un vélo")

    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_http_error_without_json_body_keeps_raw_text(monkeypatch):
    patch_request(monkeypatch, status=502, text="Bad Gateway")
    client = OllamaWrapper(base_url=URL)

    with pytest.raises(OllamaHTTPError) as exc_info:
        await client.embed(model="embeddinggemma", text="un vélo")

    assert exc_info.value.message == "Bad Gateway"


@pytest.mark.asyncio
async def test_generate_with_image_keeps_generation_metrics(monkeypatch):
    payload = {"response": "{}", "eval_count": 120, "eval_duration": 4_000_000_000, "total_duration": 6_500_000_000}
    patch_request(monkeypatch, json=payload)
    client = OllamaWrapper(base_url=URL)

    result = await client.generate_with_image(model="qwen3-vl", prompt="Décris cette image", image=b"fake image")

    assert result.eval_count == 120
    assert result.eval_duration == 4_000_000_000
    assert result.tokens_per_second == 30.0


# a missing measure, or a zero duration, must not crash (ZeroDivisionError) nor show a fake speed
@pytest.mark.parametrize("eval_count, eval_duration", [(None, 4_000_000_000), (120, None), (120, 0)])
def test_tokens_per_second_is_none_without_usable_metrics(eval_count, eval_duration):
    result = OllamaGenerateResult(response="{}", eval_count=eval_count, eval_duration=eval_duration)

    assert result.tokens_per_second is None


def capture_body(monkeypatch, json):
    """Replace httpx.AsyncClient.request: answer json, and keep the body of each request sent."""
    bodies = []

    async def fake_request(self, method, url, **kwargs):
        bodies.append(kwargs["json"])
        return httpx.Response(200, json=json, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx.AsyncClient, "request", fake_request)
    return bodies


# think is only sent when chosen: a model without thinking refuses think=true (HTTP 400)
@pytest.mark.asyncio
@pytest.mark.parametrize("think", [True, False])
async def test_generate_with_image_sends_think_when_set(monkeypatch, think):
    bodies = capture_body(monkeypatch, json={"response": "{}"})
    client = OllamaWrapper(base_url=URL)

    await client.generate_with_image(model="qwen3-vl", prompt="Décris cette image", image=b"fake image", think=think)

    assert bodies[0]["think"] is think


@pytest.mark.asyncio
async def test_generate_with_image_does_not_send_think_by_default(monkeypatch):
    bodies = capture_body(monkeypatch, json={"response": "{}"})
    client = OllamaWrapper(base_url=URL)

    await client.generate_with_image(model="qwen3-vl", prompt="Décris cette image", image=b"fake image")

    assert "think" not in bodies[0]


@pytest.mark.asyncio
async def test_generate_text_sends_think_when_set(monkeypatch):
    bodies = capture_body(monkeypatch, json={"response": "Bonjour"})
    client = OllamaWrapper(base_url=URL)

    await client.generate_text(model="qwen3", prompt="Dis bonjour", think=False)

    assert bodies[0]["think"] is False


# the reasoning of a thinking model and why the generation stopped are kept
@pytest.mark.asyncio
async def test_generate_with_image_keeps_thinking_and_done_reason(monkeypatch):
    patch_request(monkeypatch, json={"response": "{}", "thinking": "Je regarde l'image...", "done_reason": "stop"})
    client = OllamaWrapper(base_url=URL)

    result = await client.generate_with_image(model="qwen3-vl", prompt="Décris cette image", image=b"fake image")

    assert result.thinking == "Je regarde l'image..."
    assert result.done_reason == "stop"


# a boolean is an int in Python: it must not pass as a count of tokens
@pytest.mark.asyncio
async def test_generate_result_ignores_a_boolean_count(monkeypatch):
    patch_request(monkeypatch, json={"response": "{}", "eval_count": True})
    client = OllamaWrapper(base_url=URL)

    result = await client.generate_with_image(model="qwen3-vl", prompt="Décris cette image", image=b"fake image")

    assert result.eval_count is None
