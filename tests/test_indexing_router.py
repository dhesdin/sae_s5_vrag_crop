import pytest
from fastapi.testclient import TestClient

from backend.app import App
from backend.routers import indexingRouter
from v_crop_rag.service.indexing_service import IndexingAlreadyRunningError, IndexingState

RUNNING = IndexingState(status="running", total=31).to_dict()


@pytest.fixture
def client() -> TestClient:
    return TestClient(App())


def test_get_returns_current_state(monkeypatch, client):
    monkeypatch.setattr(indexingRouter, "get_indexing_state", lambda: RUNNING)

    response = client.get("/indexing/")

    assert response.status_code == 200
    assert response.json() == RUNNING


# failed images come out as {"image", "reason"}, as in the contract
def test_get_returns_failed_images(monkeypatch, client):
    done = IndexingState(status="done", done=2, total=2, indexed=1, failed=[{"image": "a.jpg", "reason": "bad json"}]).to_dict()
    monkeypatch.setattr(indexingRouter, "get_indexing_state", lambda: done)

    response = client.get("/indexing/")

    assert response.json()["failed"] == [{"image": "a.jpg", "reason": "bad json"}]


# the VLM measures of each indexed image reach the front, field by field
def test_get_returns_metrics_of_indexed_images(monkeypatch, client):
    metrics = [{"image": "a.jpg", "duration_s": 42.0, "generated_tokens": 840, "tokens_per_second": 20.0}]
    done = IndexingState(status="done", done=1, total=1, indexed=1, metrics=metrics).to_dict()
    monkeypatch.setattr(indexingRouter, "get_indexing_state", lambda: done)

    response = client.get("/indexing/")

    assert response.json()["metrics"] == metrics


# POST starts the run and answers at once with 202 and the running state
def test_post_starts_indexing_and_returns_202(monkeypatch, client):
    calls = []
    monkeypatch.setattr(indexingRouter, "start_indexing", lambda: calls.append("start"))
    monkeypatch.setattr(indexingRouter, "get_indexing_state", lambda: RUNNING)

    response = client.post("/indexing/")

    assert response.status_code == 202
    assert calls == ["start"]
    assert response.json()["status"] == "running"


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (IndexingAlreadyRunningError("busy"), 409),
        (FileNotFoundError("no dataset"), 500),
    ],
)
def test_post_converts_service_errors(monkeypatch, client, error, status):
    def fake():
        raise error

    monkeypatch.setattr(indexingRouter, "start_indexing", fake)

    response = client.post("/indexing/")

    assert response.status_code == status
