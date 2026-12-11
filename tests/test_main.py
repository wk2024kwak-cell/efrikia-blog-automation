from src.models import PressRelease
from src.main import find_new_releases


def test_find_new_releases_excludes_urls_already_in_state():
    releases = [
        PressRelease(title="A", url="https://a/", date="2026-01-01", excerpt=""),
        PressRelease(title="B", url="https://b/", date="2026-01-02", excerpt=""),
    ]
    state = {"https://a/": {}}
    assert find_new_releases(releases, state) == [releases[1]]


from unittest.mock import patch, MagicMock
import json
import runpy
import pytest
from src import main


def test_run_processes_one_new_release_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 0)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", return_value="초안"), \
         patch("src.main.github_ops.commit_and_push_state") as mock_commit, \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/1") as mock_pr, \
         patch("src.main.anthropic.Anthropic") as mock_client_cls:

        result = main.run()

    assert result == 0
    state = json.loads((tmp_path / "state" / "seen.json").read_text(encoding="utf-8"))
    assert state["https://x/release/"]["pr_url"] == "https://github.com/org/repo/pull/1"
    assert mock_commit.call_count == 2
    mock_pr.assert_called_once()
    assert (tmp_path / "site" / "content" / "blog" / "2026-12-01-t.md").exists()


def test_run_continues_after_one_release_fails_to_draft(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    failing = main.PressRelease(title="Fail", url="https://x/fail/", date="2026-12-01", excerpt="e")
    ok = main.PressRelease(title="Ok", url="https://x/ok/", date="2026-12-02", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([failing, ok], 0)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", side_effect=[RuntimeError("API down"), "초안"]), \
         patch("src.main.github_ops.commit_and_push_state"), \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/2"), \
         patch("src.main.anthropic.Anthropic"):

        result = main.run()

    assert result == 1
    state = json.loads((tmp_path / "state" / "seen.json").read_text(encoding="utf-8"))
    assert "https://x/fail/" not in state
    assert state["https://x/ok/"]["pr_url"] == "https://github.com/org/repo/pull/2"


def test_run_does_nothing_when_no_new_releases(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text(
        json.dumps({"https://x/release/": {"title": "T", "date": "2026-12-01", "seen_at": "s", "pr_url": None}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 0)), \
         patch("src.main.github_ops.commit_and_push_state") as mock_commit, \
         patch("src.main.github_ops.create_draft_pr") as mock_pr:
        result = main.run()

    assert result == 0
    mock_commit.assert_not_called()
    mock_pr.assert_not_called()


def test_run_fails_when_listing_cards_were_skipped_even_without_new_releases(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    with patch("src.main.scraper.fetch_press_releases", return_value=([], 3)), \
         patch("src.main.github_ops.commit_and_push_state") as mock_commit, \
         patch("src.main.github_ops.create_draft_pr") as mock_pr:
        result = main.run()

    assert result == 1
    mock_commit.assert_not_called()
    mock_pr.assert_not_called()


def test_run_still_processes_new_releases_but_fails_when_cards_were_skipped(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 1)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", return_value="초안"), \
         patch("src.main.github_ops.commit_and_push_state"), \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/4") as mock_pr, \
         patch("src.main.anthropic.Anthropic"):

        result = main.run()

    assert result == 1
    mock_pr.assert_called_once()
    state = json.loads((tmp_path / "state" / "seen.json").read_text(encoding="utf-8"))
    assert state["https://x/release/"]["pr_url"] == "https://github.com/org/repo/pull/4"


def test_main_module_runs_when_executed_as_script(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    with patch("src.scraper.fetch_press_releases", return_value=([], 0)):
        with pytest.raises(SystemExit) as exc_info:
            runpy.run_module("src.main", run_name="__main__")

    assert exc_info.value.code == 0


def test_run_writes_tags_from_draft_into_front_matter(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "tags.txt").write_text("Hammerspace\nHPC\n", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 0)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", return_value="태그: Hammerspace, HPC\n\n# 한국어 제목\n\n초안") as mock_draft, \
         patch("src.main.github_ops.commit_and_push_state"), \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/3"), \
         patch("src.main.anthropic.Anthropic"):

        assert main.run() == 0

    assert mock_draft.call_args.kwargs["allowed_tags"] == ["Hammerspace", "HPC"]
    written = (tmp_path / "site" / "content" / "blog" / "2026-12-01-t.md").read_text(encoding="utf-8")
    assert 'title: "한국어 제목"' in written
    assert 'tags: ["Hammerspace", "HPC"]' in written
    assert "# 한국어 제목" not in written
    assert written.endswith("\n\n초안")
