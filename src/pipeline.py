import json
import os
import re

from src.models import PressRelease

TAG_LINE_PREFIX = "태그:"


def slugify(title: str) -> str:
    lowered = title.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered)
    return slug.strip("-")


def draft_filename(release: PressRelease) -> str:
    return f"drafts/{release.date}-{slugify(release.title)}.md"


def load_tags(path: str) -> list[str]:
    """대표 태그 목록 파일을 읽는다. 빈 줄과 #으로 시작하는 줄은 건너뛴다."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        lines = [line.strip() for line in f]
    return [line for line in lines if line and not line.startswith("#")]


def split_tags(draft_markdown: str) -> tuple[list[str], str]:
    """초안 첫 줄의 '태그: a, b' 줄을 떼어 (태그 목록, 나머지 본문)으로 나눈다."""
    first_line, _, rest = draft_markdown.partition("\n")
    if not first_line.startswith(TAG_LINE_PREFIX):
        return [], draft_markdown
    tags = [t.strip() for t in first_line[len(TAG_LINE_PREFIX):].split(",") if t.strip()]
    return tags, rest.lstrip("\n")


def render_draft_file(release: PressRelease, draft_markdown: str, tags: list[str] = ()) -> str:
    tags_line = ""
    if tags:
        tags_line = f"tags: [{', '.join(json.dumps(t, ensure_ascii=False) for t in tags)}]\n"
    return (
        "---\n"
        f"source_url: {release.url}\n"
        f"source_date: {release.date}\n"
        f"{tags_line}"
        "---\n"
        "\n"
        f"{draft_markdown}"
    )
