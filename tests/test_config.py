import pytest

from v_crop_rag.config import _env_bool, _env_non_negative, _env_number_between, _env_positive_int, _env_seconds


def test_env_seconds_reads_the_variable(monkeypatch):
    monkeypatch.setenv("VCROP_TEST_TIMEOUT_S", "42.5")

    assert _env_seconds("VCROP_TEST_TIMEOUT_S", "10") == 42.5


def test_env_seconds_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_TIMEOUT_S", raising=False)

    assert _env_seconds("VCROP_TEST_TIMEOUT_S", "10") == 10.0


# a wrong value stops the app at startup with the name of the variable, not later with a vague httpx error
@pytest.mark.parametrize("raw", ["abc", "", "0", "-5", "nan"])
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


def test_env_positive_int_reads_the_variable(monkeypatch):
    monkeypatch.setenv("VCROP_TEST_COUNT", "25")

    assert _env_positive_int("VCROP_TEST_COUNT", "10") == 25


def test_env_positive_int_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_COUNT", raising=False)

    assert _env_positive_int("VCROP_TEST_COUNT", "10") == 10


# "2.5" is refused rather than rounded: a count of elements or characters is a whole number
@pytest.mark.parametrize("raw", ["abc", "", "2.5", "0", "-3"])
def test_env_positive_int_refuses_a_wrong_value(monkeypatch, raw):
    monkeypatch.setenv("VCROP_TEST_COUNT", raw)

    with pytest.raises(ValueError, match="VCROP_TEST_COUNT"):
        _env_positive_int("VCROP_TEST_COUNT", "10")


# 0 is accepted: it turns the label bonus off (pure vector ranking)
@pytest.mark.parametrize("raw, expected", [("0.25", 0.25), ("0", 0.0)])
def test_env_non_negative_reads_the_variable(monkeypatch, raw, expected):
    monkeypatch.setenv("VCROP_TEST_BONUS", raw)

    assert _env_non_negative("VCROP_TEST_BONUS", "0.1") == expected


def test_env_non_negative_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_BONUS", raising=False)

    assert _env_non_negative("VCROP_TEST_BONUS", "0.1") == 0.1


@pytest.mark.parametrize("raw", ["abc", "", "-0.1", "nan", "inf"])
def test_env_non_negative_refuses_a_wrong_value(monkeypatch, raw):
    monkeypatch.setenv("VCROP_TEST_BONUS", raw)

    with pytest.raises(ValueError, match="VCROP_TEST_BONUS"):
        _env_non_negative("VCROP_TEST_BONUS", "0.1")


# the bounds are included: -1 turns the similarity threshold off, 1 keeps only identical texts
@pytest.mark.parametrize("raw, expected", [("0.6", 0.6), ("-1", -1.0), ("1", 1.0)])
def test_env_number_between_reads_the_variable(monkeypatch, raw, expected):
    monkeypatch.setenv("VCROP_TEST_SIMILARITY", raw)

    assert _env_number_between("VCROP_TEST_SIMILARITY", "0.6", -1.0, 1.0) == expected


def test_env_number_between_uses_the_default_when_unset(monkeypatch):
    monkeypatch.delenv("VCROP_TEST_SIMILARITY", raising=False)

    assert _env_number_between("VCROP_TEST_SIMILARITY", "0.6", -1.0, 1.0) == 0.6


# 60 (a percentage instead of 0.60) is refused rather than accepted as a threshold no result can reach
@pytest.mark.parametrize("raw", ["abc", "", "60", "-1.5", "nan"])
def test_env_number_between_refuses_a_wrong_value(monkeypatch, raw):
    monkeypatch.setenv("VCROP_TEST_SIMILARITY", raw)

    with pytest.raises(ValueError, match="VCROP_TEST_SIMILARITY"):
        _env_number_between("VCROP_TEST_SIMILARITY", "0.6", -1.0, 1.0)
