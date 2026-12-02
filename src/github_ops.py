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
    subprocess.run(["git", "checkout", "-b", branch], cwd=repo_dir, check=True)
    subprocess.run(["git", "add", draft_path], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", f"Add draft: {release.title}"], cwd=repo_dir, check=True)
    subprocess.run(["git", "push", "-u", "origin", branch], cwd=repo_dir, check=True)
    gh_result = subprocess.run(
        ["gh", "pr", "create", "--title", release.title, "--body", f"Source: {release.url}", "--head", branch, "--base", base_branch],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        text=True,
    )
    pr_url = gh_result.stdout.strip().splitlines()[-1]
    subprocess.run(["git", "checkout", base_branch], cwd=repo_dir, check=True)
    return pr_url
