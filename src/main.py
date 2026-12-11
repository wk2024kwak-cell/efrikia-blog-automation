import glob
import os
from datetime import datetime, timezone

import anthropic

import src.scraper as scraper
import src.drafter as drafter
import src.pipeline as pipeline
import src.github_ops as github_ops
import src.state as state_store
from src.models import PressRelease

STATE_PATH = "state/seen.json"
TAGS_PATH = "data/tags.txt"


def find_new_releases(releases: list[PressRelease], state: dict) -> list[PressRelease]:
    return [r for r in releases if state_store.is_new(state, r.url)]


def run() -> int:
    repo_dir = os.getcwd()
    state = state_store.load_state(STATE_PATH)
    releases, skipped_cards = scraper.fetch_press_releases()
    # A skipped listing card means the page changed in a way we can't parse;
    # fail the run so it shows red instead of a silent green no-op.
    had_failure = skipped_cards > 0
    if had_failure:
        print(f"Skipped {skipped_cards} unparseable press release card(s) on the listing page")
    new_releases = find_new_releases(releases, state)
    if not new_releases:
        return 1 if had_failure else 0

    style_samples = [
        open(path, encoding="utf-8").read() for path in sorted(glob.glob("references/*.md"))
    ]
    allowed_tags = pipeline.load_tags(TAGS_PATH)
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    for release in new_releases:
        try:
            article_body = scraper.parse_article_body(scraper.fetch(release.url))
            draft_markdown = drafter.generate_draft(
                release, article_body, style_samples, client, allowed_tags=allowed_tags
            )
            tags, draft_markdown = pipeline.split_tags(draft_markdown)
            title, draft_markdown = pipeline.split_title(draft_markdown)

            draft_path = pipeline.draft_filename(release)
            os.makedirs(os.path.dirname(draft_path), exist_ok=True)
            with open(draft_path, "w", encoding="utf-8") as f:
                f.write(pipeline.render_draft_file(release, draft_markdown, tags, title))

            seen_at = datetime.now(timezone.utc).isoformat()
            state_store.mark_seen(state, release, seen_at=seen_at)
            state_store.save_state(STATE_PATH, state)
            github_ops.commit_and_push_state(
                repo_dir, STATE_PATH, f"chore: record seen press release: {release.title}"
            )

            pr_url = github_ops.create_draft_pr(release, draft_path, repo_dir)
            state_store.set_pr_url(state, release.url, pr_url)
            state_store.save_state(STATE_PATH, state)
            github_ops.commit_and_push_state(
                repo_dir, STATE_PATH, f"chore: record PR link for {release.title}"
            )
        except Exception as exc:
            had_failure = True
            print(f"Failed to process release {release.url}: {exc}")

    return 1 if had_failure else 0


if __name__ == "__main__":
    raise SystemExit(run())
