from unittest.mock import patch, call, MagicMock

import pytest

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


PR_BODY = (
    f"Source: {RELEASE.url}\n\n"
    "검토 체크리스트:\n"
    "- [ ] 규정/수치/고객명 등 사실 확인\n"
    "- [ ] 원문과 표현이 과도하게 겹치지 않는지 확인\n"
    "- [ ] 기존 블로그 시리즈와 톤이 맞는지 확인\n"
    "- [ ] 오탈자, 문법, 문맥 오류가 없는지 확인\n"
    "- [ ] 약어·전문용어가 처음 나올 때 정식 영어 표기와 함께 설명되는지 확인\n"
    "- [ ] 참고 섹션에 원문 링크가 있고, 주석의 용어 설명이 정확한지 확인\n"
    "- [ ] front matter의 tags가 data/tags.txt의 대표 태그인지 확인"
)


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
            ["gh", "pr", "create", "--title", RELEASE.title, "--body", PR_BODY, "--head", branch, "--base", "main"],
            cwd="/repo", check=True, capture_output=True, text=True,
        )
        assert calls[5] == call(["git", "checkout", "main"], cwd="/repo", check=True)


def test_create_draft_pr_checks_out_base_branch_even_if_push_fails():
    import subprocess as subprocess_module

    with patch("src.github_ops.subprocess.run") as mock_run:
        mock_run.side_effect = [
            MagicMock(),  # checkout -b
            MagicMock(),  # add
            MagicMock(),  # commit
            subprocess_module.CalledProcessError(1, ["git", "push"]),  # push fails
            MagicMock(),  # checkout main (in finally)
        ]

        with pytest.raises(subprocess_module.CalledProcessError):
            create_draft_pr(RELEASE, "drafts/x.md", "/repo")

        branch = "draft/2026-12-01-hammerspace-powers-first-super-intelligence-factory"
        assert mock_run.call_args_list[-1] == call(["git", "checkout", "main"], cwd="/repo", check=True)
