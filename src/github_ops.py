import subprocess

from src.models import PressRelease
from src.pipeline import slugify


def branch_name_for(release: PressRelease) -> str:
    return f"draft/{release.date}-{slugify(release.title)}"


def commit_and_push_state(repo_dir: str, state_path: str, message: str) -> None:
    subprocess.run(["git", "add", state_path], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=repo_dir, check=True)
    subprocess.run(["git", "push"], cwd=repo_dir, check=True)


def create_draft_pr(release: PressRelease, draft_path: str, repo_dir: str, base_branch: str = "main") -> str:
    branch = branch_name_for(release)
    pr_body = (
        f"Source: {release.url}\n\n"
        "검토 체크리스트:\n"
        "- [ ] 규정/수치/고객명 등 사실 확인\n"
        "- [ ] 원문과 표현이 과도하게 겹치지 않는지 확인\n"
        "- [ ] 기존 블로그 시리즈와 톤이 맞는지 확인\n"
        "- [ ] 오탈자, 문법, 문맥 오류가 없는지 확인\n"
        "- [ ] 약어·전문용어가 처음 나올 때 정식 영어 표기와 함께 설명되는지 확인\n"
        "- [ ] 참고 섹션에 원문 링크가 있고, 주석의 용어 설명이 정확한지 확인\n"
        "- [ ] front matter의 tags가 data/tags.txt의 대표 태그인지 확인"
    )
    subprocess.run(["git", "checkout", "-b", branch], cwd=repo_dir, check=True)
    try:
        subprocess.run(["git", "add", draft_path], cwd=repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", f"Add draft: {release.title}"], cwd=repo_dir, check=True)
        subprocess.run(["git", "push", "-u", "origin", branch], cwd=repo_dir, check=True)
        gh_result = subprocess.run(
            ["gh", "pr", "create", "--title", release.title, "--body", pr_body, "--head", branch, "--base", base_branch],
            cwd=repo_dir,
            check=True,
            capture_output=True,
            text=True,
        )
        return gh_result.stdout.strip().splitlines()[-1]
    finally:
        subprocess.run(["git", "checkout", base_branch], cwd=repo_dir, check=True)
