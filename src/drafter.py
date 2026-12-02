from src.models import PressRelease


def build_prompt(release: PressRelease, article_body: str, style_samples: list[str]) -> str:
    samples_block = "\n\n---\n\n".join(style_samples)
    return (
        "당신은 (주)이프리키아테크놀로지의 기술 블로그 작성자입니다.\n\n"
        f"다음 Hammerspace 보도자료를 바탕으로 efrikia 블로그용 한국어 글을 작성하세요.\n\n"
        f"제목: {release.title}\n"
        f"원문 URL: {release.url}\n"
        f"날짜: {release.date}\n\n"
        f"본문:\n{article_body}\n\n"
        "다음 기존 efrikia 블로그 글들을 스타일 참고자료로 삼아, 비슷한 톤과 구조를 유지하세요:\n\n"
        f"{samples_block}\n\n"
        "지침:\n"
        "- 한국어로 작성하세요.\n"
        "- 원문을 그대로 번역하지 말고, 한국 시장 맥락과 efrikia의 관점을 반영해 재구성하세요.\n"
        "- 제공된 샘플 글과 비슷한 톤과 구조를 유지하세요.\n"
        "- 확인되지 않은 규정·수치·고객명을 만들어내지 말고, 원문에 없는 사실은 쓰지 마세요.\n"
        "- 샘플 글과 비슷한 분량과 구조(인사말로 시작, 소제목이 있는 여러 섹션, "
        "비즈니스 가치·시사점, 마무리 추천 문단)를 갖추세요. 한두 문단짜리 요약으로 끝내지 마세요.\n"
    )


def generate_draft(
    release: PressRelease,
    article_body: str,
    style_samples: list[str],
    client,
    model: str = "claude-sonnet-5",
) -> str:
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        messages=[{"role": "user", "content": build_prompt(release, article_body, style_samples)}],
    )
    return next(block.text for block in response.content if block.type == "text")
