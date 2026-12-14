import httpx
import pytest

from v_crop_rag.ollama_client.ollama_wrapper_iut import (
    OllamaConnectionError,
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
