from src.models import PressRelease


def build_prompt(
    release: PressRelease,
    article_body: str,
    style_samples: list[str],
    allowed_tags: list[str] = (),
) -> str:
    samples_block = "\n\n---\n\n".join(style_samples)
    if allowed_tags:
        tag_rule = (
            "- 글의 맨 첫 줄에 `태그: 태그1, 태그2, ...` 형식으로 태그 3~6개를 쓰세요. "
            f"태그는 다음 대표 태그 목록에서만 고르세요: {', '.join(allowed_tags)}\n"
        )
    else:
        tag_rule = "- 글의 맨 첫 줄에 `태그: 태그1, 태그2, ...` 형식으로 태그 3~6개를 쓰세요.\n"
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
        "\n작성 규칙:\n"
        "- 구어체로 쓰되 격식체(~입니다, ~습니다)를 유지하세요.\n"
        "- 영어 약어나 핵심 고유명사가 처음 나올 때는 한국어 표기 뒤 괄호에 정식 영어 표기를 넣고, "
        "이후 약어로 쓸 경우 '이하 약어'를 덧붙이세요. "
        "예: 소프트웨어 정의 스토리지(Software Defined Storage, 이하 SDS)\n"
        "- 글 제목은 `#` 하나로 쓰고, 본문 소제목은 `##`부터 시작하세요. "
        "고유명사가 아니면 소제목은 한국어로 쓰세요.\n"
        "- 본문 다음에 아래 순서로 마무리 섹션을 두세요:\n"
        "  1. `## 마치며`: 핵심 정리와 efrikia의 추천 문단\n"
        f"  2. `## 참고`: 원문 보도자료 링크({release.url})를 포함해 참고한 자료를 불릿 목록으로\n"
        "  3. `## 주석`: 본문에서 보충 설명이 필요한 전문용어를 `- **용어(English term):** 설명` "
        "형식의 불릿 목록으로 (각주 문법 `[^1]`은 쓰지 마세요)\n"
        f"{tag_rule}"
    )


def generate_draft(
    release: PressRelease,
    article_body: str,
    style_samples: list[str],
    client,
    model: str = "claude-sonnet-5",
    allowed_tags: list[str] = (),
) -> str:
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        messages=[{
            "role": "user",
            "content": build_prompt(release, article_body, style_samples, allowed_tags=allowed_tags),
        }],
    )
    return next(block.text for block in response.content if block.type == "text")
