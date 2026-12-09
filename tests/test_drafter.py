from src.models import PressRelease
from src.drafter import build_prompt, generate_draft

RELEASE = PressRelease(
    title="Hammerspace Powers First Super Intelligence Factory",
    url="https://hammerspace.com/release/",
    date="2026-12-01",
    excerpt="A short excerpt.",
)


def test_build_prompt_includes_release_and_style_samples():
    prompt = build_prompt(RELEASE, "Full article body text.", ["Sample post one.", "Sample post two."])
    assert RELEASE.title in prompt
    assert RELEASE.url in prompt
    assert "Full article body text." in prompt
    assert "Sample post one." in prompt
    assert "Sample post two." in prompt
    assert "한국어" in prompt
    assert "그대로 번역" in prompt
    assert "확인되지 않은" in prompt
    assert "소제목" in prompt
    assert "요약으로 끝내지" in prompt


from types import SimpleNamespace
from unittest.mock import MagicMock


def test_generate_draft_calls_client_with_expected_args_and_returns_text():
    fake_response = SimpleNamespace(content=[SimpleNamespace(type="text", text="생성된 초안 본문")])
    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_response

    result = generate_draft(RELEASE, "Full article body text.", ["Sample post one."], fake_client)

    assert result == "생성된 초안 본문"
    _, kwargs = fake_client.messages.create.call_args
    assert kwargs["model"] == "claude-sonnet-5"
    assert kwargs["max_tokens"] == 16000
    assert "temperature" not in kwargs
    assert "top_p" not in kwargs
    assert "top_k" not in kwargs
    assert kwargs["messages"] == [{
        "role": "user",
        "content": build_prompt(RELEASE, "Full article body text.", ["Sample post one."]),
    }]


def test_generate_draft_skips_leading_thinking_block():
    fake_response = SimpleNamespace(content=[
        SimpleNamespace(type="thinking", thinking=""),
        SimpleNamespace(type="text", text="초안 본문"),
    ])
    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_response

    result = generate_draft(RELEASE, "Full article body text.", ["Sample post one."], fake_client)

    assert result == "초안 본문"


def test_build_prompt_includes_writing_conventions():
    prompt = build_prompt(RELEASE, "본문", ["샘플"])
    assert "격식체" in prompt
    assert "이하 SDS" in prompt  # 약어 첫 등장 표기 예시
    assert "## 마치며" in prompt
    assert "## 참고" in prompt
    assert "## 주석" in prompt
    assert RELEASE.url in prompt.split("## 참고", 1)[1]


def test_build_prompt_lists_allowed_tags_and_tag_line_format():
    prompt = build_prompt(RELEASE, "본문", ["샘플"], allowed_tags=["Hammerspace", "데이터 오케스트레이션"])
    assert "Hammerspace, 데이터 오케스트레이션" in prompt
    assert "태그:" in prompt


def test_generate_draft_passes_allowed_tags_into_prompt():
    fake_client = MagicMock()
    fake_client.messages.create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text="x")])

    generate_draft(RELEASE, "본문", ["샘플"], fake_client, allowed_tags=["HPC"])

    _, kwargs = fake_client.messages.create.call_args
    assert kwargs["messages"][0]["content"] == build_prompt(RELEASE, "본문", ["샘플"], allowed_tags=["HPC"])
