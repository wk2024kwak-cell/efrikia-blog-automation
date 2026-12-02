from src.models import PressRelease
from src.pipeline import slugify, draft_filename, render_draft_file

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
