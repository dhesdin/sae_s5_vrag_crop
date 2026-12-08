from v_crop_rag.service.indexing_service import IndexingState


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
        "error": None,
    }


# update counts every processed image in done, and turns failed tuples into dicts
def test_update_copies_counts_of_partial_result():
    state = IndexingState()

    state.update({"indexed": ["a.jpg", "b.jpg"], "skipped": ["c.jpg"], "failed": [("d.jpg", "bad json")]})

    assert state.indexed == 2
    assert state.skipped == 1
    assert state.failed == [{"image": "d.jpg", "reason": "bad json"}]
    assert state.done == 4


# the state does not keep a reference to the dict index_dataset keeps filling
def test_update_is_not_changed_by_later_progress():
    state = IndexingState()
    progress = {"indexed": ["a.jpg"], "skipped": [], "failed": []}

    state.update(progress)
    progress["indexed"].append("b.jpg")  # index_dataset goes on, without calling update yet

    assert state.indexed == 1
    assert state.done == 1


# two states do not share the same failed list (the default_factory trap)
def test_states_do_not_share_failed_list():
    first = IndexingState()
    second = IndexingState()

    first.failed.append({"image": "a.jpg", "reason": "bad json"})

    assert second.failed == []
