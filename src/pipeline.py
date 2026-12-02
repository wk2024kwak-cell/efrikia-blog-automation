import re

from src.models import PressRelease


def slugify(title: str) -> str:
    lowered = title.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered)
    return slug.strip("-")


def draft_filename(release: PressRelease) -> str:
    return f"drafts/{release.date}-{slugify(release.title)}.md"


def render_draft_file(release: PressRelease, draft_markdown: str) -> str:
    return (
        "---\n"
        f"source_url: {release.url}\n"
        f"source_date: {release.date}\n"
        "---\n"
        "\n"
        f"{draft_markdown}"
    )
