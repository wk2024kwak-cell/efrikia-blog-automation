from src.models import PressRelease
from src.pipeline import slugify, draft_filename, render_draft_file, split_tags, load_tags

RELEASE = PressRelease(
    title="Hammerspace Powers First Super Intelligence Factory!",
    url="https://hammerspace.com/release/",
    date="2026-12-01",
    excerpt="e",
)


def test_slugify_lowercases_and_strips_punctuation():
    assert slugify(RELEASE.title) == "hammerspace-powers-first-super-intelligence-factory"


def test_draft_filename_uses_date_and_slug():
    assert draft_filename(RELEASE) == "drafts/2026-12-01-hammerspace-powers-first-super-intelligence-factory.md"


def test_render_draft_file_includes_front_matter_and_body():
    rendered = render_draft_file(RELEASE, "초안 본문입니다.")
    assert rendered == (
        "---\n"
        "source_url: https://hammerspace.com/release/\n"
        "source_date: 2026-12-01\n"
        "---\n"
        "\n"
        "초안 본문입니다."
    )


def test_render_draft_file_writes_tags_when_given():
    rendered = render_draft_file(RELEASE, "본문", tags=["Hammerspace", "HPC"])
    assert rendered == (
        "---\n"
        "source_url: https://hammerspace.com/release/\n"
        "source_date: 2026-12-01\n"
        'tags: ["Hammerspace", "HPC"]\n'
        "---\n"
        "\n"
        "본문"
    )


def test_split_tags_parses_leading_tag_line_and_strips_it():
    tags, body = split_tags("태그: Hammerspace, HPC , AI 스토리지\n\n# 제목\n본문")
    assert tags == ["Hammerspace", "HPC", "AI 스토리지"]
    assert body == "# 제목\n본문"


def test_split_tags_without_tag_line_returns_draft_unchanged():
    draft = "# 제목\n태그: 본문 중간은 무시"
    assert split_tags(draft) == ([], draft)


def test_load_tags_skips_comments_and_blank_lines(tmp_path):
    path = tmp_path / "tags.txt"
    path.write_text("# 대표 태그\nHammerspace\n\nHPC\n", encoding="utf-8")
    assert load_tags(str(path)) == ["Hammerspace", "HPC"]


def test_load_tags_missing_file_returns_empty(tmp_path):
    assert load_tags(str(tmp_path / "none.txt")) == []
