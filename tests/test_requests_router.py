import re

import pytest
from fastapi.testclient import TestClient

from backend.app import App
from backend.routers import requestsRouter
from v_crop_rag.ollama_client.ollama_wrapper_iut import (
    OllamaConnectionError,
    OllamaHTTPError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)

RESULTS = [
    {"image": "market_0.jpg", "distance": 0.531, "similarity": 0.734, "matched": "ananas jaune dans un bac"},
    {"image": "kitchen_0.jpg", "distance": 0.602, "similarity": 0.699, "matched": "ananas sur une table"},
]


@pytest.fixture
def client() -> TestClient:
    return TestClient(App())


# Replace the real search_images (Ollama + Chroma) with a fake one
def _patch_search(monkeypatch, fake) -> None:
    monkeypatch.setattr(requestsRouter, "search_images", fake)


def _raising(error: Exception):
    async def fake(query: str, k: int = 5) -> list[dict]:
        raise error

    return fake


def test_search_returns_results_with_rank(monkeypatch, client):
    calls = []

    async def fake(query: str, k: int = 5) -> list[dict]:
        calls.append((query, k))
        return RESULTS

    _patch_search(monkeypatch, fake)

    response = client.post("/requests/", json={"query": "un ananas", "k": 3})

    assert response.status_code == 200
    assert calls == [("un ananas", 3)]
    body = response.json()
    assert [r["rank"] for r in body] == [1, 2]
    assert body[0] == {"rank": 1, **RESULTS[0]}


def test_search_k_defaults_to_5(monkeypatch, client):
    calls = []

    async def fake(query: str, k: int = 5) -> list[dict]:
        calls.append(k)
        return []

    _patch_search(monkeypatch, fake)

    response = client.post("/requests/", json={"query": "un ananas"})

    assert response.status_code == 200
    assert response.json() == []
    assert calls == [5]


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ValueError("query is blank"), 422),
        (OllamaConnectionError("unreachable"), 503),
        (FileNotFoundError("data/chroma not found"), 500),
        (OllamaTimeoutError("no answer in 10 s"), 504),
        (OllamaModelNotFoundError(404, "model 'x' not found"), 502),
        (OllamaHTTPError(500, "model requires more system memory"), 502),
        (OllamaResponseError("not json"), 502),
    ],
)
def test_search_converts_service_errors(monkeypatch, client, error, status):
    _patch_search(monkeypatch, _raising(error))

    response = client.post("/requests/", json={"query": "un ananas"})

    assert response.status_code == status


# the demo case of the subject: Ollama answers 500, the user sees why
def test_search_ollama_500_returns_502_with_ollama_message(monkeypatch, client):
    _patch_search(monkeypatch, _raising(OllamaHTTPError(500, "model requires more system memory")))

    response = client.post("/requests/", json={"query": "un ananas"})

    assert response.status_code == 502
    assert response.json() == {"detail": "Erreur du serveur Ollama (HTTP 500) : model requires more system memory"}


# a missing model is told apart from a generic Ollama error, though both are 502
def test_search_model_not_found_names_the_problem(monkeypatch, client):
    _patch_search(monkeypatch, _raising(OllamaModelNotFoundError(404, "model 'x' not found")))

    response = client.post("/requests/", json={"query": "un ananas"})

    assert response.json() == {"detail": "Modèle introuvable sur le serveur Ollama : model 'x' not found"}


@pytest.mark.parametrize("payload", [{"query": "un ananas", "k": 0}, {"k": 3}, {"query": "un ananas", "k": "abc"}])
def test_search_rejects_invalid_body(monkeypatch, client, payload):
    _patch_search(monkeypatch, _raising(AssertionError("search_images should not be called")))

    response = client.post("/requests/", json=payload)

    assert response.status_code == 422


# the search time goes back in the standard Server-Timing header, in ms
def test_search_sends_its_duration_in_server_timing(monkeypatch, client):
    async def fake(query: str, k: int = 5) -> list[dict]:
        return RESULTS

    _patch_search(monkeypatch, fake)

    response = client.post("/requests/", json={"query": "un ananas"})

    assert re.fullmatch(r"search;dur=\d+\.\d", response.headers["server-timing"])


# without expose_headers, the browser hides Server-Timing from the front (other origin: port 8080 vs 8000)
def test_cors_lets_the_front_read_server_timing(monkeypatch, client):
    async def fake(query: str, k: int = 5) -> list[dict]:
        return []

    _patch_search(monkeypatch, fake)

    response = client.post("/requests/", json={"query": "un ananas"}, headers={"Origin": "http://localhost:8080"})

    assert "server-timing" in response.headers["access-control-expose-headers"].lower()
