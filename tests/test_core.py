from pathlib import Path

import pytest
from chromadb.api.types import validate_metadata

from v_crop_rag.config import ELEMENTS_PER_IMAGE
from v_crop_rag.ollama_client.base import BaseEmbedding, BaseVLM, GenerationMetrics
from v_crop_rag.ollama_client.ollama_wrapper_iut import (
    OllamaConnectionError,
    OllamaHTTPError,
    OllamaModelNotFoundError,
    OllamaTimeoutError,
    OllamaTruncatedResponseError,
)
from v_crop_rag.service.core import index_dataset, index_image, search_image
from v_crop_rag.service.parsing import VLMResponseParsingError
from v_crop_rag.service.schemas import BoundingBox, DetectedObject, ImageDescription
from v_crop_rag.storage.base import BaseVectorIndex, VectoreSearchResult


class EmbeddingError(Exception):
    """Raised by FakeEmbedding to simulate a failure during embedding."""


def build_description_json(
    main_subject="un vélo rouge appuyé contre un mur",
    background="rue pavée en ville, façade d'immeuble en pierre, fin de journée",
    detected_objects=None,
):
    """Build a VLM JSON response from a real ImageDescription, never hand-written JSON."""
    if detected_objects is None:
        detected_objects = []

    description = ImageDescription(
        main_subject=main_subject,
        background=background,
        detected_objects=detected_objects,
    )
    return description.model_dump_json()


class FakeVLM(BaseVLM):
    """Fake VLM: always returns the same response, remembers each call."""

    def __init__(self, response):
        self.response = response
        self.calls = []

    async def generate(self, prompt, image):
        self.calls.append((prompt, image))
        return self.response


class FakeEmbedding(BaseEmbedding):
    """Fake embedding: always returns the same vector, remembers each text received."""

    def __init__(self, vector=None, fail_at=None):
        if vector is None:
            vector = [0.1, 0.2, 0.3]
        self.vector = vector
        self.fail_at = fail_at
        self.texts = []
        self.call_count = 0

    async def embed(self, text):
        self.call_count += 1
        self.texts.append(text)
        if self.fail_at is not None and self.call_count == self.fail_at:
            raise EmbeddingError("embedding failed")
        return self.vector


class FakeIndex(BaseVectorIndex):
    """Fake index: remembers every entry added and every query, returns prepared results."""

    def __init__(self, results=None):
        if results is None:
            results = []
        self.results = results
        self.added = []
        self.query_calls = []

    def add(self, id, vector, metadata):
        self.added.append((id, vector, metadata))

    def query(self, vector, k=5):
        self.query_calls.append((vector, k))
        return self.results

    def exists(self, id):
        return any(entry_id == id for entry_id, _, _ in self.added)


def make_result(entry_id, distance, image, text="un vélo rouge"):
    """Build a search result the way the index returns it."""
    metadata = {"image": image, "type": "object", "text": text}
    return VectoreSearchResult(id=entry_id, distance=distance, similarity=1 - distance / 2, metadata=metadata)

    def exists(self, id):
        return any(entry_id == id for entry_id, _, _ in self.added)


# background, then the detected objects, then the main subject last, in that exact order
@pytest.mark.asyncio
async def test_writes_background_objects_and_main_subject_in_order():
    objects = [
        DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt"),
        DetectedObject(label="panneau de signalisation", color="bleu", position="en haut à droite", state=None),
    ]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    ids_written = []
    for entry in index.added:
        ids_written.append(entry[0])

    assert ids_written == ["photo:background", "photo:0", "photo:1", "photo:main"]


# the returned count always matches how many entries were actually written
@pytest.mark.asyncio
async def test_return_value_equals_number_of_adds():
    objects = [DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt")]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    count, _ = await index_image(Path("photo"), vlm, embedding, index)

    assert count == len(index.added)


# an object with nothing to embed is skipped, the next object keeps its original index
@pytest.mark.asyncio
async def test_object_with_empty_text_is_skipped():
    objects = [
        DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt"),
        DetectedObject(label="", color=None, position="quelque part", state=None),
        DetectedObject(label="panneau de signalisation", color="bleu", position="en haut à droite", state=None),
    ]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    ids_written = []
    for entry in index.added:
        ids_written.append(entry[0])

    assert "photo:0" in ids_written
    assert "photo:2" in ids_written
    assert "photo:1" not in ids_written


# if an embed call fails, the exception propagates and nothing is written to the index
@pytest.mark.asyncio
async def test_embed_failure_writes_nothing():
    objects = [DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt")]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding(fail_at=2)  # 1st call = background, 2nd call = the object
    index = FakeIndex()

    with pytest.raises(EmbeddingError):
        await index_image(Path("photo"), vlm, embedding, index)

    assert index.added == []


# a non-JSON VLM response fails parsing before any embedding or write happens
@pytest.mark.asyncio
async def test_non_json_response_raises_parsing_error():
    vlm = FakeVLM("ceci n'est pas du json du tout")
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(VLMResponseParsingError):
        await index_image(Path("photo"), vlm, embedding, index)

    assert embedding.texts == []
    assert index.added == []


# an empty main_subject is rejected before any embedding or write happens
@pytest.mark.asyncio
async def test_empty_main_subject_raises_value_error():
    vlm = FakeVLM(build_description_json(main_subject=""))
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(ValueError):
        await index_image(Path("photo"), vlm, embedding, index)

    assert embedding.texts == []
    assert index.added == []


# a whitespace-only main_subject is rejected the same way as an empty one
@pytest.mark.asyncio
async def test_blank_main_subject_raises_value_error():
    vlm = FakeVLM(build_description_json(main_subject="   "))
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(ValueError):
        await index_image(Path("photo"), vlm, embedding, index)

    assert embedding.texts == []
    assert index.added == []


# a wrong image_path type is rejected before the VLM is ever called
@pytest.mark.asyncio
async def test_wrong_image_path_type_raises_before_vlm_call():
    vlm = FakeVLM(build_description_json())
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(TypeError):
        await index_image("photo.jpg", vlm, embedding, index)

    assert vlm.calls == []


# the object's position never appears in the embedded text, only label/color/state do
@pytest.mark.asyncio
async def test_object_position_not_in_embedded_text():
    objects = [DetectedObject(label="vélo", color="rouge", position="en haut à gauche", state="à l'arrêt")]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    object_text = embedding.texts[1]  # 0 = background, 1 = object, 2 = main subject
    assert object_text == "vélo rouge à l'arrêt"
    assert "en haut à gauche" not in object_text


# bbox presence/absence is reflected exactly in has_bbox and the bbox_* metadata keys
@pytest.mark.asyncio
async def test_bbox_metadata_reflects_presence_or_absence():
    objects = [
        DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt", bounding_box=None),
        DetectedObject(
            label="panneau de signalisation",
            color="bleu",
            position="en haut à droite",
            state=None,
            bounding_box=BoundingBox(x=1, y=2, width=3, height=4),
        ),
    ]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    metadata_without_bbox = None
    metadata_with_bbox = None
    for entry_id, vector, metadata in index.added:
        if entry_id == "photo:0":
            metadata_without_bbox = metadata
        if entry_id == "photo:1":
            metadata_with_bbox = metadata

    assert metadata_without_bbox["has_bbox"] is False
    assert "bbox_x" not in metadata_without_bbox

    assert metadata_with_bbox["has_bbox"] is True
    assert "bbox_x" in metadata_with_bbox
    assert "bbox_y" in metadata_with_bbox
    assert "bbox_width" in metadata_with_bbox
    assert "bbox_height" in metadata_with_bbox


# every metadata dict written to the index is accepted by Chroma's own validator
@pytest.mark.asyncio
async def test_all_metadata_is_valid_for_chroma():
    objects = [
        DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt"),
        DetectedObject(
            label="panneau de signalisation",
            color=None,
            position="en haut à droite",
            state=None,
            bounding_box=BoundingBox(x=1, y=2, width=3, height=4),
        ),
    ]
    vlm = FakeVLM(build_description_json(detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    for entry_id, vector, metadata in index.added:
        validate_metadata(metadata)
        for value in metadata.values():
            assert value is not None
            assert not isinstance(value, dict)


# an empty background is skipped, but the objects and the main subject are still indexed
@pytest.mark.asyncio
async def test_empty_background_is_skipped():
    objects = [DetectedObject(label="vélo", color="rouge", position="centre", state="à l'arrêt")]
    vlm = FakeVLM(build_description_json(background="   ", detected_objects=objects))
    embedding = FakeEmbedding()
    index = FakeIndex()

    await index_image(Path("photo"), vlm, embedding, index)

    ids_written = []
    for entry in index.added:
        ids_written.append(entry[0])

    assert ids_written == ["photo:0", "photo:main"]


class DownVLM(BaseVLM):
    """Fake VLM: the Ollama server is down."""

    async def generate(self, prompt, image):
        raise OllamaConnectionError("server down")


# measures of a fake VLM, which cannot measure its generations
NO_METRICS = {"duration_s": None, "generated_tokens": None, "tokens_per_second": None}


# every image is indexed and listed, nothing fails
@pytest.mark.asyncio
async def test_index_dataset_indexes_every_image():
    vlm = FakeVLM(build_description_json())

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())

    assert result == {
        "indexed": ["a.jpg", "b.jpg"],
        "skipped": [],
        "failed": [],
        "metrics": [{"image": "a.jpg", **NO_METRICS}, {"image": "b.jpg", **NO_METRICS}],
    }


# call twice to check that already indexed images are skipped
@pytest.mark.asyncio
async def test_index_dataset_skips_already_indexed_images():
    vlm = FakeVLM(build_description_json())
    index = FakeIndex()
    images = [Path("a.jpg"), Path("b.jpg")]

    await index_dataset(images, vlm, FakeEmbedding(), index)
    result = await index_dataset(images, vlm, FakeEmbedding(), index)

    assert result == {"indexed": [], "skipped": ["a.jpg", "b.jpg"], "failed": [], "metrics": []}


# a bad VLM answer does not stop the run: both images are listed as failed
@pytest.mark.asyncio
async def test_index_dataset_continues_after_bad_answer():
    vlm = FakeVLM("not json at all")

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())

    assert result["indexed"] == []
    assert [name for name, reason in result["failed"]] == ["a.jpg", "b.jpg"]


# a server error is not caught: it stops the whole run
@pytest.mark.asyncio
async def test_index_dataset_stops_on_connection_error():
    with pytest.raises(OllamaConnectionError):
        await index_dataset([Path("a.jpg")], DownVLM(), FakeEmbedding(), FakeIndex())


class FailingVLM(FakeVLM):
    """Fake VLM: raises the given error for the images named in fail_on, answers normally for the others."""

    def __init__(self, error, fail_on):
        super().__init__(build_description_json())
        self.error = error
        self.fail_on = fail_on

    async def generate(self, prompt, image):
        if Path(image).name in self.fail_on:
            raise self.error
        return await super().generate(prompt, image)


# a too slow image is skipped, the next one is still indexed
@pytest.mark.asyncio
async def test_index_dataset_skips_image_on_timeout():
    vlm = FailingVLM(OllamaTimeoutError("no answer in 300 s"), fail_on={"a.jpg"})

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())

    assert result["indexed"] == ["b.jpg"]
    assert result["failed"] == [("a.jpg", "no answer in 300 s")]


# an answer cut by the full context window is skipped, the next image is still indexed
@pytest.mark.asyncio
async def test_index_dataset_skips_image_on_truncated_answer():
    vlm = FailingVLM(OllamaTruncatedResponseError("answer cut after 2496 generated tokens"), fail_on={"a.jpg"})

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())

    assert result["indexed"] == ["b.jpg"]
    assert result["failed"] == [("a.jpg", "answer cut after 2496 generated tokens")]


# an Ollama error on one image (e.g. 500, out of memory) is skipped, the next one is still indexed
@pytest.mark.asyncio
async def test_index_dataset_skips_image_on_ollama_http_error():
    vlm = FailingVLM(OllamaHTTPError(500, "model requires more system memory"), fail_on={"a.jpg"})

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())

    assert result["indexed"] == ["b.jpg"]
    assert [name for name, reason in result["failed"]] == ["a.jpg"]
    assert "500" in result["failed"][0][1]


# a missing model would fail every image the same way: it stops the whole run
@pytest.mark.asyncio
async def test_index_dataset_stops_on_model_not_found():
    vlm = FailingVLM(OllamaModelNotFoundError(404, "model 'x' not found"), fail_on={"a.jpg", "b.jpg"})

    with pytest.raises(OllamaModelNotFoundError):
        await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex())


# records (indexed, skipped, failed) counts each time index_dataset reports progress
def make_progress_recorder():
    calls = []

    def on_progress(progress):
        calls.append((len(progress["indexed"]), len(progress["skipped"]), len(progress["failed"])))

    return calls, on_progress


# progress is reported after each image, skipped ones included
@pytest.mark.asyncio
async def test_index_dataset_reports_progress_after_each_image():
    vlm = FakeVLM(build_description_json())
    index = FakeIndex()
    await index_dataset([Path("a.jpg")], vlm, FakeEmbedding(), index)  # a.jpg is now indexed
    calls, on_progress = make_progress_recorder()

    await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), index, on_progress=on_progress)

    assert calls == [(0, 1, 0), (1, 1, 0)]


# failed images count as progress too, so the bar can reach 100 %
@pytest.mark.asyncio
async def test_index_dataset_reports_failed_images_as_progress():
    vlm = FakeVLM("not json at all")
    calls, on_progress = make_progress_recorder()

    await index_dataset([Path("a.jpg"), Path("b.jpg")], vlm, FakeEmbedding(), FakeIndex(), on_progress=on_progress)

    assert calls == [(0, 0, 1), (0, 0, 2)]


# an error stops the run: the interrupted image is never reported
@pytest.mark.asyncio
async def test_index_dataset_no_progress_for_interrupted_image():
    calls, on_progress = make_progress_recorder()

    with pytest.raises(OllamaConnectionError):
        await index_dataset([Path("a.jpg")], DownVLM(), FakeEmbedding(), FakeIndex(), on_progress=on_progress)

    assert calls == []


# two elements of the same image give a single result
@pytest.mark.asyncio
async def test_search_returns_one_result_per_image():
    results = [
        make_result("a:0", 0.2, "a.jpg"),
        make_result("a:1", 0.4, "a.jpg"),
        make_result("b:0", 0.5, "b.jpg"),
    ]

    found = await search_image("vélo", FakeEmbedding(), FakeIndex(results))

    images = []
    for row in found:
        images.append(row["image"])
    assert images == ["a.jpg", "b.jpg"]


# the distance and the matched text come from the closest element of the image
@pytest.mark.asyncio
async def test_search_keeps_closest_element_of_each_image():
    results = [
        make_result("a:0", 0.2, "a.jpg", text="vélo rouge"),
        make_result("a:1", 0.4, "a.jpg", text="casque noir"),
    ]

    found = await search_image("vélo", FakeEmbedding(), FakeIndex(results))

    assert found == [{"image": "a.jpg", "distance": 0.2, "similarity": 0.9, "matched": "vélo rouge"}]


# the similarity comes from the index as is: search_image does not recompute it
@pytest.mark.asyncio
async def test_search_forwards_similarity_from_index():
    results = [
        VectoreSearchResult(id="a:0", distance=0.2, similarity=0.42, metadata={"image": "a.jpg", "type": "object", "text": "vélo"}),
    ]

    found = await search_image("vélo", FakeEmbedding(), FakeIndex(results))

    assert found[0]["similarity"] == 0.42


# a meaningless query still gets nearest neighbours: below the threshold, nothing is returned
@pytest.mark.asyncio
async def test_search_returns_nothing_when_closest_element_is_below_min_similarity():
    results = [
        make_result("a:0", 0.9, "a.jpg"),  # similarity 0.55
        make_result("b:0", 1.0, "b.jpg"),  # similarity 0.50
    ]

    found = await search_image("azerty qsdf", FakeEmbedding(), FakeIndex(results), min_similarity=0.6)

    assert found == []


# the threshold rejects the whole query, not image by image: weaker images of a matching query are kept
@pytest.mark.asyncio
async def test_search_keeps_every_image_when_closest_element_reaches_min_similarity():
    results = [
        make_result("a:0", 0.8, "a.jpg"),  # similarity 0.60, exactly the threshold
        make_result("b:0", 1.2, "b.jpg"),  # similarity 0.40
    ]

    found = await search_image("vélo", FakeEmbedding(), FakeIndex(results), min_similarity=0.6)

    assert [r["image"] for r in found] == ["a.jpg", "b.jpg"]


# the threshold uses the raw similarity: the label bonus moves an element in the ranking, not above the threshold
@pytest.mark.asyncio
async def test_min_similarity_ignores_the_label_bonus():
    metadata = {"image": "a.jpg", "type": "object", "text": "vélo", "label": "vélo"}
    labelled = VectoreSearchResult(id="a:0", distance=0.9, similarity=0.55, metadata=metadata)

    found = await search_image("un vélo", FakeEmbedding(), FakeIndex([labelled]), min_similarity=0.6)

    assert found == []


# None (default) = no threshold, the behaviour of the scripts and of the tests above
@pytest.mark.asyncio
async def test_search_without_min_similarity_returns_low_scores():
    found = await search_image("azerty qsdf", FakeEmbedding(), FakeIndex([make_result("a:0", 1.2, "a.jpg")]))

    assert [r["image"] for r in found] == ["a.jpg"]


@pytest.mark.asyncio
@pytest.mark.parametrize("min_similarity", ["0.6", True])
async def test_min_similarity_must_be_a_number_or_none(min_similarity):
    with pytest.raises(TypeError):
        await search_image("vélo", FakeEmbedding(), FakeIndex(), min_similarity=min_similarity)


# only k images are returned
@pytest.mark.asyncio
async def test_search_returns_at_most_k_images():
    results = [
        make_result("a:0", 0.1, "a.jpg"),
        make_result("b:0", 0.2, "b.jpg"),
        make_result("c:0", 0.3, "c.jpg"),
    ]

    found = await search_image("vélo", FakeEmbedding(), FakeIndex(results), k=2)

    images = []
    for row in found:
        images.append(row["image"])
    assert images == ["a.jpg", "b.jpg"]


# the index is asked for k * ELEMENTS_PER_IMAGE elements, not k
@pytest.mark.asyncio
async def test_search_asks_index_for_k_times_elements_per_image():
    index = FakeIndex()

    await search_image("vélo", FakeEmbedding(), index, k=3)

    assert index.query_calls[0][1] == 3 * ELEMENTS_PER_IMAGE


# a query that is not a string is rejected before any embedding or index call
@pytest.mark.asyncio
async def test_search_rejects_non_string_query():
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(TypeError):
        await search_image(123, embedding, index)

    assert embedding.texts == []
    assert index.query_calls == []


# an empty or blank query is rejected before any embedding or index call
@pytest.mark.asyncio
async def test_search_rejects_blank_query():
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(ValueError):
        await search_image("   ", embedding, index)

    assert embedding.texts == []
    assert index.query_calls == []


# a bool is not accepted as k, even though isinstance(True, int) is True in Python
@pytest.mark.asyncio
async def test_search_rejects_bool_k():
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(TypeError):
        await search_image("vélo", embedding, index, k=True)

    assert index.query_calls == []


# k below 1 is rejected
@pytest.mark.asyncio
async def test_search_rejects_k_below_one():
    embedding = FakeEmbedding()
    index = FakeIndex()

    with pytest.raises(ValueError):
        await search_image("vélo", embedding, index, k=0)

    assert index.query_calls == []


# a query longer than 100 characters is cut before it is embedded
@pytest.mark.asyncio
async def test_search_truncates_long_query():
    embedding = FakeEmbedding()

    await search_image("a" * 150, embedding, FakeIndex())

    assert len(embedding.texts[0]) == 100


# a label named in the query beats a slightly closer element
@pytest.mark.asyncio
async def test_search_ranks_label_match_first():
    close = make_result("a:0", 0.50, "a.jpg")
    labelled = make_result("b:0", 0.55, "b.jpg")
    labelled.metadata["label"] = "vélo"
    found = await search_image("un vélo", FakeEmbedding(), FakeIndex([close, labelled]))
    assert [row["image"] for row in found] == ["b.jpg", "a.jpg"]


class MeasuredVLM(FakeVLM):
    """Fake VLM that also gives the measures of its generation, like OllamaVLM."""

    async def generate_with_metrics(self, prompt, image):
        return await self.generate(prompt, image), GenerationMetrics(duration_s=42.0, generated_tokens=840, tokens_per_second=20.0)


# the VLM measures come out in the result, for the indexed images only (a skipped image costs no generation)
@pytest.mark.asyncio
async def test_index_dataset_keeps_vlm_metrics_of_indexed_images():
    index = FakeIndex()
    await index_dataset([Path("a.jpg")], MeasuredVLM(build_description_json()), FakeEmbedding(), index)

    result = await index_dataset([Path("a.jpg"), Path("b.jpg")], MeasuredVLM(build_description_json()), FakeEmbedding(), index)

    assert result["metrics"] == [{"image": "b.jpg", "duration_s": 42.0, "generated_tokens": 840, "tokens_per_second": 20.0}]
