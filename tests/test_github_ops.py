from unittest.mock import patch, call, MagicMock

from src.models import PressRelease
from src.github_ops import branch_name_for, commit_and_push_state, create_draft_pr

RELEASE = PressRelease(
    title="Hammerspace Powers First Super Intelligence Factory",
    url="https://hammerspace.com/release/",
    date="2026-12-01",
    excerpt="e",
)


def test_branch_name_for_uses_date_and_slug():
    assert branch_name_for(RELEASE) == "draft/2026-12-01-hammerspace-powers-first-super-intelligence-factory"


def test_commit_and_push_state_runs_add_commit_push_in_order():
    with patch("src.github_ops.subprocess.run") as mock_run:
        commit_and_push_state("/repo", "state/seen.json", "chore: record seen release")
        assert mock_run.call_args_list == [
            call(["git", "add", "state/seen.json"], cwd="/repo", check=True),
            call(["git", "commit", "-m", "chore: record seen release"], cwd="/repo", check=True),
            call(["git", "push"], cwd="/repo", check=True),
        ]


def test_create_draft_pr_runs_git_and_gh_then_returns_pr_url():
    with patch("src.github_ops.subprocess.run") as mock_run:
        gh_result = MagicMock(stdout="https://github.com/org/repo/pull/1\n")
        mock_run.side_effect = [MagicMock(), MagicMock(), MagicMock(), MagicMock(), gh_result, MagicMock()]

        pr_url = create_draft_pr(RELEASE, "drafts/2026-12-01-hammerspace-powers-first-super-intelligence-factory.md", "/repo")

        assert pr_url == "https://github.com/org/repo/pull/1"
        branch = "draft/2026-12-01-hammerspace-powers-first-super-intelligence-factory"
        calls = mock_run.call_args_list
        assert calls[0] == call(["git", "checkout", "-b", branch], cwd="/repo", check=True)
        assert calls[1] == call(["git", "add", "drafts/2026-12-01-hammerspace-powers-first-super-intelligence-factory.md"], cwd="/repo", check=True)
        assert calls[2] == call(["git", "commit", "-m", f"Add draft: {RELEASE.title}"], cwd="/repo", check=True)
        assert calls[3] == call(["git", "push", "-u", "origin", branch], cwd="/repo", check=True)
        assert calls[4] == call(
            ["gh", "pr", "create", "--title", RELEASE.title, "--body", f"Source: {RELEASE.url}", "--head", branch, "--base", "main"],
            cwd="/repo", check=True, capture_output=True, text=True,
        )
        assert calls[5] == call(["git", "checkout", "main"], cwd="/repo", check=True)
