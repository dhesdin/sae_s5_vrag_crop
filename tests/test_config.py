import pytest

from v_crop_rag.config import _env_bool, _env_seconds


def test_env_seconds_reads_the_variable(monkeypatch):
    monkeypatch.setenv("VCROP_TEST_TIMEOUT_S", "42.5")

    assert _env_seconds("VCROP_TEST_TIMEOUT_S", "10") == 42.5


def test_env_seconds_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_TIMEOUT_S", raising=False)

    assert _env_seconds("VCROP_TEST_TIMEOUT_S", "10") == 10.0


# a wrong value stops the app at startup with the name of the variable, not later with a vague httpx error
@pytest.mark.parametrize("raw", ["abc", "", "0", "-5"])
def test_env_seconds_refuses_a_wrong_value(monkeypatch, raw):
    monkeypatch.setenv("VCROP_TEST_TIMEOUT_S", raw)

    with pytest.raises(ValueError, match="VCROP_TEST_TIMEOUT_S"):
        _env_seconds("VCROP_TEST_TIMEOUT_S", "10")


@pytest.mark.parametrize("raw, expected", [("true", True), ("false", False), ("TRUE", True), (" False ", False)])
def test_env_bool_reads_true_or_false(monkeypatch, raw, expected):
    monkeypatch.setenv("VCROP_TEST_FLAG", raw)

    assert _env_bool("VCROP_TEST_FLAG", "false") is expected


def test_env_bool_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_FLAG", raising=False)

    assert _env_bool("VCROP_TEST_FLAG", "false") is False


# "yes" or "1" are refused rather than guessed: the app stops at startup with the name of the variable
@pytest.mark.parametrize("raw", ["yes", "1", ""])
def test_env_bool_refuses_a_wrong_value(monkeypatch, raw):
    monkeypatch.setenv("VCROP_TEST_FLAG", raw)

    with pytest.raises(ValueError, match="VCROP_TEST_FLAG"):
        _env_bool("VCROP_TEST_FLAG", "false")
