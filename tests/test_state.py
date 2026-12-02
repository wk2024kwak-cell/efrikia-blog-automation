import pytest

from src.models import PressRelease
from src.state import load_state, save_state, is_new, mark_seen, set_pr_url


def test_load_state_returns_empty_dict_when_file_missing(tmp_path):
    assert load_state(str(tmp_path / "missing.json")) == {}


def test_save_then_load_round_trips(tmp_path):
    path = str(tmp_path / "seen.json")
    save_state(path, {"https://x/": {"title": "T", "date": "2026-01-01", "seen_at": "s", "pr_url": None}})
    assert load_state(path) == {"https://x/": {"title": "T", "date": "2026-01-01", "seen_at": "s", "pr_url": None}}


def test_is_new_true_for_unknown_url_false_for_known():
    state = {"https://known/": {}}
    assert is_new(state, "https://unknown/") is True
    assert is_new(state, "https://known/") is False


def test_mark_seen_adds_entry_with_null_pr_url():
    state = {}
    release = PressRelease(title="T", url="https://x/", date="2026-01-01", excerpt="e")
    mark_seen(state, release, seen_at="2026-01-02T00:00:00+00:00")
    assert state["https://x/"] == {"title": "T", "date": "2026-01-01", "seen_at": "2026-01-02T00:00:00+00:00", "pr_url": None}


def test_set_pr_url_updates_existing_entry():
    state = {"https://x/": {"title": "T", "date": "d", "seen_at": "s", "pr_url": None}}
    set_pr_url(state, "https://x/", "https://github.com/org/repo/pull/1")
    assert state["https://x/"]["pr_url"] == "https://github.com/org/repo/pull/1"


def test_set_pr_url_raises_key_error_for_unknown_url():
    with pytest.raises(KeyError):
        set_pr_url({}, "https://missing/", "https://github.com/org/repo/pull/1")
