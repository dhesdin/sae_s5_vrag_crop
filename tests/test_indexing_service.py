from pathlib import Path

import pytest

from tests.test_core import DownVLM, FailingVLM, FakeEmbedding, FakeIndex, FakeVLM, build_description_json
from v_crop_rag.config import INDEXING_TIMEOUT_S, VLM_NUM_PREDICT, VLM_TEMPERATURE, VLM_THINK
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaModelNotFoundError
from v_crop_rag.service import indexing_service
from v_crop_rag.service.indexing_service import IndexingAlreadyRunningError, IndexingState, run_indexing
from v_crop_rag.service.schemas import ImageDescription


# a fresh state is case 1 of the contract: never started
def test_initial_state_is_idle():
    state = IndexingState()

    assert state.to_dict() == {
        "status": "idle",
        "done": 0,
        "total": 0,
        "indexed": 0,
        "skipped": 0,
        "failed": [],
        "metrics": [],
        "error": None,
    }


# update counts every processed image in done, and turns failed tuples into dicts
def test_update_copies_counts_of_partial_result():
    state = IndexingState()

    state.update({"indexed": ["a.jpg", "b.jpg"], "skipped": ["c.jpg"], "failed": [("d.jpg", "bad json")], "metrics": []})

    assert state.indexed == 2
    assert state.skipped == 1
    assert state.failed == [{"image": "d.jpg", "reason": "bad json"}]
    assert state.done == 4


# the state does not keep a reference to the dict index_dataset keeps filling
def test_update_is_not_changed_by_later_progress():
    state = IndexingState()
    progress = {"indexed": ["a.jpg"], "skipped": [], "failed": [], "metrics": [{"image": "a.jpg", "duration_s": 42.0}]}

    state.update(progress)
    progress["indexed"].append("b.jpg")  # index_dataset goes on, without calling update yet
    progress["metrics"].append({"image": "b.jpg", "duration_s": 50.0})

    assert state.indexed == 1
    assert state.done == 1
    assert state.metrics == [{"image": "a.jpg", "duration_s": 42.0}]


# two states do not share the same failed list (the default_factory trap)
def test_states_do_not_share_failed_list():
    first = IndexingState()
    second = IndexingState()

    first.failed.append({"image": "a.jpg", "reason": "bad json"})

    assert second.failed == []


class BrokenVLM(FakeVLM):
    """Fake VLM: an unexpected error, which is not an Ollama connection error."""

    def __init__(self):
        super().__init__(response="")

    async def generate(self, prompt, image):
        raise RuntimeError("disk full")


IMAGES = [Path("a.jpg"), Path("b.jpg")]


# case 3 of the contract: every image processed, status "done"
@pytest.mark.asyncio
async def test_run_indexing_ends_done():
    state = IndexingState()

    await run_indexing(state, IMAGES, FakeVLM(build_description_json()), FakeEmbedding(), FakeIndex())

    assert state.status == "done"
    assert state.total == 2
    assert state.done == 2
    assert state.indexed == 2
    assert state.error is None


# bad VLM answers are listed in failed, but the run still ends "done"
@pytest.mark.asyncio
async def test_run_indexing_with_failed_images_ends_done():
    state = IndexingState()

    await run_indexing(state, IMAGES, FakeVLM("not json at all"), FakeEmbedding(), FakeIndex())

    assert state.status == "done"
    assert state.done == 2
    assert [entry["image"] for entry in state.failed] == ["a.jpg", "b.jpg"]


# case 4 of the contract: Ollama down, the error is stored and never raised
@pytest.mark.asyncio
async def test_run_indexing_ollama_down_ends_error():
    state = IndexingState()

    await run_indexing(state, IMAGES, DownVLM(), FakeEmbedding(), FakeIndex())

    assert state.status == "error"
    assert state.error == "Serveur Ollama injoignable"
    assert state.done == 0


# a missing model stops the run with a message that names the problem
@pytest.mark.asyncio
async def test_run_indexing_model_not_found_ends_error():
    state = IndexingState()
    vlm = FailingVLM(OllamaModelNotFoundError(404, "model 'x' not found"), fail_on={"a.jpg", "b.jpg"})

    await run_indexing(state, IMAGES, vlm, FakeEmbedding(), FakeIndex())

    assert state.status == "error"
    assert state.error == "Modèle introuvable sur le serveur Ollama : model 'x' not found"


# any other error is stored too, so the state never stays "running"
@pytest.mark.asyncio
async def test_run_indexing_unexpected_error_ends_error():
    state = IndexingState()

    await run_indexing(state, IMAGES, BrokenVLM(), FakeEmbedding(), FakeIndex())

    assert state.status == "error"
    assert "disk full" in state.error


# the real dependencies follow the configuration: VLM temperature and long indexing timeout
def test_build_indexing_dependencies_uses_config(monkeypatch, tmp_path):
    monkeypatch.setattr(indexing_service, "CHROMA_PATH", tmp_path / "chroma")

    vlm, embedding, index = indexing_service.build_indexing_dependencies()

    assert vlm.temperature == VLM_TEMPERATURE
    assert vlm.think == VLM_THINK
    assert vlm.num_predict == VLM_NUM_PREDICT
    assert vlm._client._timeout_s == INDEXING_TIMEOUT_S
    assert vlm._output_schema == ImageDescription.model_json_schema()


@pytest.fixture
def fake_indexing(monkeypatch):
    """Fresh module state, a fake dataset of 2 images and fake models: no Ollama, no Chroma."""
    monkeypatch.setattr(indexing_service, "_state", IndexingState())
    monkeypatch.setattr(indexing_service, "_task", None)
    monkeypatch.setattr(indexing_service, "list_dataset_images", lambda: IMAGES)
    monkeypatch.setattr(indexing_service, "build_indexing_dependencies", lambda: (FakeVLM(build_description_json()), FakeEmbedding(), FakeIndex()))


def test_state_is_idle_before_any_run(fake_indexing):
    assert indexing_service.get_indexing_state()["status"] == "idle"


# "running" is visible right after start_indexing, before the background task has even started
@pytest.mark.asyncio
async def test_start_indexing_is_running_right_away(fake_indexing):
    indexing_service.start_indexing()

    state = indexing_service.get_indexing_state()
    assert state["status"] == "running"
    assert state["total"] == 2

    await indexing_service._task  # let the background run finish
    assert indexing_service.get_indexing_state()["status"] == "done"


# a second click while running is refused (409 in the API)
@pytest.mark.asyncio
async def test_second_start_while_running_is_refused(fake_indexing):
    indexing_service.start_indexing()

    with pytest.raises(IndexingAlreadyRunningError):
        indexing_service.start_indexing()

    await indexing_service._task


# once a run is over, a new one can be started (e.g. after adding images)
@pytest.mark.asyncio
async def test_can_start_again_after_done(fake_indexing):
    indexing_service.start_indexing()
    await indexing_service._task

    indexing_service.start_indexing()

    assert indexing_service.get_indexing_state()["status"] == "running"
    await indexing_service._task
