# Hammerspace 블로그 초안 자동화 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hammerspace 뉴스룸의 보도자료를 매일 자동으로 감지해, efrikia 블로그용 한글 초안을 생성하고 GitHub PR로 올리는 자동화 파이프라인을 구축한다.

**Architecture:** GitHub Actions가 매일 한 번 Python 스크립트(`src/main.py`)를 실행한다. 스크립트는 `hammerspace.com/news-room/` 목록 페이지를 스크래핑해 저장소 내 상태 파일(`state/seen.json`)과 비교하고, 신규 보도자료마다: (1) 기사 본문을 가져와 Claude API로 한글 초안을 생성, (2) 상태 파일에 "처리됨"으로 기록해 즉시 `main`에 직접 커밋(초안 리뷰 여부와 무관하게 중복 방지), (3) 초안 파일은 별도 브랜치에 커밋해 `gh pr create`로 PR을 올리고, PR 링크를 다시 상태 파일에 기록해 `main`에 커밋한다. 발행(티스토리 업로드)은 범위 밖이며 사람이 PR을 검토·머지 후 직접 수행한다.

**Tech Stack:** Python 3.12, requests, beautifulsoup4, anthropic (Claude API SDK), pytest, GitHub Actions, GitHub CLI (`gh`)

**Spec:** `C:\11. Claude\efrikia-blog-automation\docs\superpowers\specs\2026-12-02-hammerspace-blog-draft-automation-design.md`

## Global Constraints

- 티스토리 Open API는 2024년 2월 전면 종료되어 자동 발행은 범위 밖이다. 사람이 직접 발행한다.
- v1 감지 소스는 Hammerspace 뉴스룸의 "보도자료(Press Releases)" 섹션(`https://hammerspace.com/news-room/`)만이다. 블로그, "언론 보도(In The News)", "보도 자료실(Press Kit)", Secuvy 등 다른 소스는 제외한다.
- 초안은 한국어로만 작성하고, 원문을 그대로 번역/복제하지 않고 한국 시장 맥락과 efrikia 관점을 반영해 재구성한다.
- 상태(`state/seen.json`)는 초안 생성이 완료된 시점에 기록하며, 이후 PR이 머지되든 닫히든 그 기록을 유지한다(재시도하려면 상태 파일에서 해당 항목을 수동으로 지워야 한다).
- 한 실행에 여러 신규 보도자료가 발견되면 보도자료마다 별도 브랜치/PR을 생성한다.
- 스타일 참고 자료는 저장소 내 고정 샘플 파일(`references/*.md`)을 사용하며, 매 실행마다 efrikia.tistory.com을 스크래핑하지 않는다.
- 실행 주기는 일 1회(GitHub Actions cron)이다.
- Anthropic API 키는 claude.ai 구독 계정과 별개로 발급받아야 하며, GitHub 저장소 시크릿 `ANTHROPIC_API_KEY`로 보관한다.

## Review Focus

- 스크래핑 결과가 0건(페이지 구조 변경 등)일 때 파이프라인이 크래시 없이 조용히 종료하는가 — Task 1, Task 6.
- 보도자료 1건 처리 중 예외(Anthropic API 오류, 네트워크 오류, git/gh 실패)가 발생해도 나머지 건 처리가 계속되고, 실패한 건은 상태에 기록되지 않아 다음 실행에 재시도되는가 — Task 6.
- 이미 상태 파일에 있는 URL은 다시 초안화/PR 생성되지 않는가(중복 PR 금지) — Task 2, Task 6.
- 목록 페이지의 날짜 형식("Month D, YYYY" 또는 약어 월 "Mon D, YYYY"/"Mon. D, YYYY")이 예상과 다르거나 요소·링크 `href`가 빠진 카드는 그 카드만 건너뛰고 경고를 출력하는가(조용히 잘못된 날짜를 쓰지 않고, 카드 하나 때문에 전체 실행이 멈추지 않는가) — Task 1.
- 건너뛴 카드가 1개라도 있으면 새 보도자료 처리는 그대로 하되 `run()`이 `1`을 반환해 실행이 실패로 드러나는가(카드는 찾았지만 날짜 표기나 카드 안 요소가 모두 바뀌어 전부 건너뛰어져도 조용한 초록불로 끝나지 않는가). 단, `.blog-card__body` 셀렉터 자체가 카드를 하나도 찾지 못하는 경우는 위의 "0건" 항목대로 조용히 종료하며 감지하지 못한다 — Task 1, Task 6.
- `gh pr create` 실패(인증 안 됨, push 충돌 등) 시 상태 기록보다 먼저 실패해서 재시도가 가능한 순서로 호출되는가 — Task 5.

---

## Task 1: 뉴스룸 스크래퍼

**Files:**
- Create: `src/models.py`
- Create: `src/scraper.py`
- Create: `requirements.txt`
- Test: `tests/test_scraper.py`

**Interfaces:**
- Produces:
  - `models.PressRelease` — `@dataclass` with fields `title: str`, `url: str`, `date: str` (ISO `YYYY-MM-DD`), `excerpt: str`.
  - `scraper.parse_press_releases(html: str) -> tuple[list[PressRelease], int]` — (파싱된 보도자료, 건너뛴 카드 수)
  - `scraper.parse_article_body(html: str) -> str`
  - `scraper.fetch(url: str) -> str`
  - `scraper.fetch_press_releases(listing_url: str = "https://hammerspace.com/news-room/") -> tuple[list[PressRelease], int]`

실제 페이지 구조(2026-12-02 확인): 각 보도자료는 `<div class="... blog-card__body">` 블록 안에 `<p class="... blog-card__date">December 1, 2026</p>`, `<h2 class="... blog-card__title ...">`<a href="...">제목</a></h2>`, `<p class="... blog-card__excerpt">...</p>`가 들어 있다. 기사 본문 페이지는 `<div class="... hs-blog__content">` 안에 여러 `<p>`로 되어 있다.

- [ ] **Step 1: requirements.txt 작성**

```
requests
beautifulsoup4
anthropic
pytest
```

- [ ] **Step 2: 실패하는 테스트 작성 — `parse_press_releases`**

```python
# tests/test_scraper.py
from src.scraper import parse_press_releases, parse_article_body

LISTING_HTML = """
<div class="blog-card__body">
  <p class="blog-card__date">December 1, 2026</p>
  <h2 class="blog-card__title blog-card__title--feature">
    <a href="https://hammerspace.com/release-one/">Release One Title</a>
  </h2>
  <p class="blog-card__excerpt">Excerpt one.</p>
</div>
<div class="blog-card__body">
  <p class="blog-card__date">November 23, 2026</p>
  <h2 class="blog-card__title">
    <a href="https://hammerspace.com/release-two/">Release Two Title</a>
  </h2>
  <p class="blog-card__excerpt">Excerpt two.</p>
</div>
"""

def test_parse_press_releases_returns_all_cards_in_order():
    releases, skipped = parse_press_releases(LISTING_HTML)
    assert skipped == 0
    assert len(releases) == 2
    assert releases[0].title == "Release One Title"
    assert releases[0].url == "https://hammerspace.com/release-one/"
    assert releases[0].date == "2026-12-01"
    assert releases[0].excerpt == "Excerpt one."
    assert releases[1].date == "2026-11-23"

def test_parse_press_releases_returns_empty_list_when_no_cards():
    assert parse_press_releases("<html><body>no cards here</body></html>") == ([], 0)
```

- [ ] **Step 3: 테스트가 실패하는지 확인**

Run: `pytest tests/test_scraper.py -v`
Expected: FAIL with `ModuleNotFoundError` or `ImportError` (parse_press_releases not defined yet)

- [ ] **Step 4: `models.PressRelease`와 `scraper.parse_press_releases` 구현**

`src/models.py`에 `PressRelease` dataclass(위 필드)를 정의한다.

`src/scraper.py`에서 BeautifulSoup으로 `.blog-card__body` 요소를 순서대로 순회하고, 각 요소 안의 `.blog-card__date`, `.blog-card__title a`, `.blog-card__excerpt`를 읽어 `PressRelease`를 만든다. 날짜는 `_parse_date()`가 마침표를 제거한 뒤 `"%B %d, %Y"`(December 1, 2026)와 `"%b %d, %Y"`(Dec 1, 2026 / Dec. 1, 2026)를 차례로 시도해 `.strftime("%Y-%m-%d")`로 정규화한다. 어느 형식에도 맞지 않으면 `None`을 돌려주고, `parse_press_releases`는 그 카드만 건너뛰며 날짜 문자열과 URL을 담은 경고를 `print`로 출력한다(조용히 틀린 날짜를 쓰지 않되, 카드 하나 때문에 전체 실행이 멈추지 않도록). 날짜·제목 링크·요약 요소가 없거나 제목 링크에 `href`가 없는 카드도 같은 방식으로 건너뛴다. 건너뛴 카드 수를 세어 `(releases, skipped)`로 함께 반환해, `run()`이 실행 실패로 집계할 수 있게 한다.

- [ ] **Step 5: 테스트 통과 확인**

Run: `pytest tests/test_scraper.py -v`
Expected: PASS (위 2개 테스트)

- [ ] **Step 6: 날짜 형식이 예상과 다를 때·약어 월일 때의 테스트 추가 (Review Focus)**

```python
def test_parse_press_releases_skips_card_with_unexpected_date_format_and_warns(capsys):
    bad_html = LISTING_HTML.replace("December 1, 2026", "2026/12/01")
    releases, skipped = parse_press_releases(bad_html)
    assert skipped == 1
    assert [r.url for r in releases] == ["https://hammerspace.com/release-two/"]
    assert releases[0].date == "2026-11-23"
    out = capsys.readouterr().out
    assert "2026/12/01" in out
    assert "https://hammerspace.com/release-one/" in out


def test_parse_press_releases_accepts_abbreviated_month():
    abbreviated_html = LISTING_HTML.replace("December 1, 2026", "Dec 1, 2026").replace(
        "November 23, 2026", "Nov. 23, 2026"
    )
    releases, skipped = parse_press_releases(abbreviated_html)
    assert skipped == 0
    assert [r.date for r in releases] == ["2026-12-01", "2026-11-23"]
```

Run: `pytest tests/test_scraper.py -v` — Expected: PASS

- [ ] **Step 7: `parse_article_body` 테스트 작성 및 구현**

```python
ARTICLE_HTML = """
<div class="hs-blog__content">
  <p>First paragraph.</p>
  <p>Second paragraph.</p>
</div>
"""

def test_parse_article_body_joins_paragraphs():
    assert parse_article_body(ARTICLE_HTML) == "First paragraph.\n\nSecond paragraph."

def test_parse_article_body_returns_empty_string_when_missing():
    assert parse_article_body("<html><body>nothing</body></html>") == ""
```

`parse_article_body`는 `.hs-blog__content` 안의 모든 `<p>`의 `get_text(strip=True)`를 `"\n\n"`으로 join한다. 컨테이너가 없으면 `""`을 반환한다.

Run: `pytest tests/test_scraper.py -v` — Expected: PASS (전체)

- [ ] **Step 8: `fetch`와 `fetch_press_releases` 작성 (네트워크 호출은 mock)**

```python
from unittest.mock import patch, MagicMock

def test_fetch_returns_response_text():
    with patch("src.scraper.requests.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=200, text="<html>ok</html>")
        from src.scraper import fetch
        assert fetch("https://example.com") == "<html>ok</html>"
        mock_get.return_value.raise_for_status.assert_called_once()

def test_fetch_press_releases_parses_fetched_html():
    with patch("src.scraper.fetch", return_value=LISTING_HTML) as mock_fetch:
        from src.scraper import fetch_press_releases
        releases, skipped = fetch_press_releases("https://hammerspace.com/news-room/")
        mock_fetch.assert_called_once_with("https://hammerspace.com/news-room/")
        assert len(releases) == 2
        assert skipped == 0
```

`fetch(url)`은 `requests.get(url, timeout=15)`를 호출하고 `raise_for_status()` 후 `.text`를 반환한다. `fetch_press_releases(listing_url=...)`는 `fetch(listing_url)`의 결과를 `parse_press_releases`에 넘긴다.

Run: `pytest tests/test_scraper.py -v` — Expected: PASS (전체)

- [ ] **Step 9: Commit**

```bash
git add src/models.py src/scraper.py requirements.txt tests/test_scraper.py
git commit -m "feat: scrape Hammerspace newsroom press releases"
```

---

## Task 2: 상태 저장소

**Files:**
- Create: `src/state.py`
- Test: `tests/test_state.py`

**Interfaces:**
- Consumes: `models.PressRelease` (Task 1)
- Produces:
  - `state.load_state(path: str) -> dict`
  - `state.save_state(path: str, state: dict) -> None`
  - `state.is_new(state: dict, url: str) -> bool`
  - `state.mark_seen(state: dict, release: PressRelease, seen_at: str) -> None`
  - `state.set_pr_url(state: dict, url: str, pr_url: str) -> None`

상태 파일 한 항목의 모양: `{"title": str, "date": str, "seen_at": str, "pr_url": str | None}`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_state.py
import json
import pytest
from src.models import PressRelease
from src.state import load_state, save_state, is_new, mark_seen, set_pr_url

def test_load_state_returns_empty_dict_when_file_missing(tmp_path):
    assert load_state(str(tmp_path / "missing.json")) == {}

def test_save_then_load_round_trips(tmp_path):
    path = str(tmp_path / "seen.json")
    save_state(path, {"https://x/": {"title": "T", "date": "2026-01-01", "seen_at": "s", "pr_url": None}})
    assert load_state(path) == {"https://x/": {"title": "T", "date": "2026-01-01", "seen_at": "s", "pr_url": None}}

def test_is_new_true_for_unknown_url_false_for_known():
    state = {"https://known/": {}}
    assert is_new(state, "https://unknown/") is True
    assert is_new(state, "https://known/") is False

def test_mark_seen_adds_entry_with_null_pr_url():
    state = {}
    release = PressRelease(title="T", url="https://x/", date="2026-01-01", excerpt="e")
    mark_seen(state, release, seen_at="2026-01-02T00:00:00+00:00")
    assert state["https://x/"] == {"title": "T", "date": "2026-01-01", "seen_at": "2026-01-02T00:00:00+00:00", "pr_url": None}

def test_set_pr_url_updates_existing_entry():
    state = {"https://x/": {"title": "T", "date": "d", "seen_at": "s", "pr_url": None}}
    set_pr_url(state, "https://x/", "https://github.com/org/repo/pull/1")
    assert state["https://x/"]["pr_url"] == "https://github.com/org/repo/pull/1"

def test_set_pr_url_raises_key_error_for_unknown_url():
    with pytest.raises(KeyError):
        set_pr_url({}, "https://missing/", "https://github.com/org/repo/pull/1")
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_state.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `src/state.py` 구현**

`load_state`: 파일이 없으면 `{}`, 있으면 `json.load`. `save_state`: `json.dump(state, f, indent=2, ensure_ascii=False)`. `is_new`: `url not in state`. `mark_seen`: `state[release.url] = {...}` (위 모양대로, `pr_url`은 `None`). `set_pr_url`: `state[url]["pr_url"] = pr_url` (키가 없으면 `KeyError`가 자연히 발생하게 둔다).

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_state.py -v`
Expected: PASS (전체)

- [ ] **Step 5: Commit**

```bash
git add src/state.py tests/test_state.py
git commit -m "feat: add seen-state store for detected press releases"
```

---

## Task 3: Claude 초안 생성기

**Files:**
- Create: `src/drafter.py`
- Test: `tests/test_drafter.py`

**Interfaces:**
- Consumes: `models.PressRelease` (Task 1)
- Produces:
  - `drafter.build_prompt(release: PressRelease, article_body: str, style_samples: list[str]) -> str`
  - `drafter.generate_draft(release: PressRelease, article_body: str, style_samples: list[str], client, model: str = "claude-sonnet-5") -> str`

- [ ] **Step 1: 실패하는 테스트 작성 — `build_prompt`**

```python
# tests/test_drafter.py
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_drafter.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `build_prompt` 구현**

보도자료 제목/URL/날짜/본문과 스타일 샘플들을 모두 프롬프트 문자열에 포함시키고, "한국어로 작성", "원문을 그대로 번역하지 말고 재구성", "제공된 샘플 글과 비슷한 톤·구조 유지" 같은 지시문을 넣는다. 지시문은 Review Focus/Global Constraints의 재구성 요구사항을 반영해야 한다.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_drafter.py -v`
Expected: PASS

- [ ] **Step 5: 실패하는 테스트 작성 — `generate_draft`**

```python
from types import SimpleNamespace
from unittest.mock import MagicMock

def test_generate_draft_calls_client_with_expected_args_and_returns_text():
    fake_response = SimpleNamespace(content=[SimpleNamespace(text="생성된 초안 본문")])
    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_response

    result = generate_draft(RELEASE, "Full article body text.", ["Sample post one."], fake_client)

    assert result == "생성된 초안 본문"
    _, kwargs = fake_client.messages.create.call_args
    assert kwargs["model"] == "claude-sonnet-5"
    assert kwargs["max_tokens"] == 4096
    assert kwargs["temperature"] == 0.7
    assert kwargs["messages"] == [{
        "role": "user",
        "content": build_prompt(RELEASE, "Full article body text.", ["Sample post one."]),
    }]
```

- [ ] **Step 6: 테스트 실패 확인**

Run: `pytest tests/test_drafter.py -v`
Expected: FAIL (`generate_draft` not defined)

- [ ] **Step 7: `generate_draft` 구현**

`client.messages.create(model=model, max_tokens=4096, temperature=0.7, messages=[{"role": "user", "content": build_prompt(release, article_body, style_samples)}])`를 호출하고 `response.content[0].text`를 반환한다.

- [ ] **Step 8: 테스트 통과 확인**

Run: `pytest tests/test_drafter.py -v`
Expected: PASS (전체)

- [ ] **Step 9: Commit**

```bash
git add src/drafter.py tests/test_drafter.py
git commit -m "feat: generate Korean draft via Claude API"
```

---

## Task 4: 파일명/초안 파일 포맷

**Files:**
- Create: `src/pipeline.py`
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `models.PressRelease` (Task 1)
- Produces:
  - `pipeline.slugify(title: str) -> str`
  - `pipeline.draft_filename(release: PressRelease) -> str`
  - `pipeline.render_draft_file(release: PressRelease, draft_markdown: str) -> str`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# tests/test_pipeline.py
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_pipeline.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `src/pipeline.py` 구현**

`slugify`: 소문자화 후 영숫자가 아닌 연속된 문자를 `-` 하나로 치환, 앞뒤 `-` 제거. `draft_filename`: `f"drafts/{release.date}-{slugify(release.title)}.md"`. `render_draft_file`: 위 테스트의 정확한 포맷으로 문자열을 만든다.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_pipeline.py -v`
Expected: PASS (전체)

- [ ] **Step 5: Commit**

```bash
git add src/pipeline.py tests/test_pipeline.py
git commit -m "feat: add draft filename and file rendering helpers"
```

---

## Task 5: Git/PR 연동

**Files:**
- Create: `src/github_ops.py`
- Test: `tests/test_github_ops.py`

**Interfaces:**
- Consumes: `models.PressRelease` (Task 1), `pipeline.slugify` (Task 4)
- Produces:
  - `github_ops.branch_name_for(release: PressRelease) -> str`
  - `github_ops.commit_and_push_state(repo_dir: str, state_path: str, message: str) -> None`
  - `github_ops.create_draft_pr(release: PressRelease, draft_path: str, repo_dir: str, base_branch: str = "main") -> str`

모든 git/gh 호출은 `subprocess.run(..., check=True)`를 통해서만 이루어진다 (테스트에서 `subprocess.run`을 patch하기 위함). `commit_and_push_state`를 호출할 때 커밋할 변경사항이 없는 경우는 호출하는 쪽(Task 6)의 책임이다 — 이 함수는 항상 변경사항이 있다고 가정한다.

- [ ] **Step 1: 실패하는 테스트 작성 — `branch_name_for`**

```python
# tests/test_github_ops.py
from src.models import PressRelease
from src.github_ops import branch_name_for, commit_and_push_state, create_draft_pr

RELEASE = PressRelease(
    title="Hammerspace Powers First Super Intelligence Factory",
    url="https://hammerspace.com/release/",
    date="2026-12-01",
    excerpt="e",
)

def test_branch_name_for_uses_date_and_slug():
    assert branch_name_for(RELEASE) == "draft/2026-12-01-hammerspace-powers-first-super-intelligence-factory"
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: FAIL

- [ ] **Step 3: `branch_name_for` 구현**

`f"draft/{release.date}-{slugify(release.title)}"` (Task 4의 `slugify` 재사용). 60자를 넘으면 자른다.

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: PASS

- [ ] **Step 5: 실패하는 테스트 작성 — `commit_and_push_state`**

```python
from unittest.mock import patch, call

def test_commit_and_push_state_runs_add_commit_push_in_order():
    with patch("src.github_ops.subprocess.run") as mock_run:
        commit_and_push_state("/repo", "state/seen.json", "chore: record seen release")
        assert mock_run.call_args_list == [
            call(["git", "add", "state/seen.json"], cwd="/repo", check=True),
            call(["git", "commit", "-m", "chore: record seen release"], cwd="/repo", check=True),
            call(["git", "push"], cwd="/repo", check=True),
        ]
```

- [ ] **Step 6: 테스트 실패 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: FAIL

- [ ] **Step 7: `commit_and_push_state` 구현**

Step 5 테스트의 호출 순서 그대로 세 번의 `subprocess.run` 호출을 수행한다.

- [ ] **Step 8: 테스트 통과 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: PASS

- [ ] **Step 9: 실패하는 테스트 작성 — `create_draft_pr`**

```python
from unittest.mock import MagicMock

def test_create_draft_pr_runs_git_and_gh_then_returns_pr_url():
    with patch("src.github_ops.subprocess.run") as mock_run:
        gh_result = MagicMock(stdout="https://github.com/org/repo/pull/1\n")
        mock_run.side_effect = [MagicMock(), MagicMock(), MagicMock(), MagicMock(), gh_result, MagicMock()]

        pr_url = create_draft_pr(RELEASE, "drafts/2026-12-01-hammerspace-powers-first-super-intelligence-factory.md", "/repo")

        assert pr_url == "https://github.com/org/repo/pull/1"
        branch = "draft/2026-12-01-hammerspace-powers-first-super-intelligence-factory"
        calls = mock_run.call_args_list
        assert calls[0] == call(["git", "checkout", "-b", branch], cwd="/repo", check=True)
        assert calls[1] == call(["git", "add", "drafts/2026-12-01-hammerspace-powers-first-super-intelligence-factory.md"], cwd="/repo", check=True)
        assert calls[2] == call(["git", "commit", "-m", f"Add draft: {RELEASE.title}"], cwd="/repo", check=True)
        assert calls[3] == call(["git", "push", "-u", "origin", branch], cwd="/repo", check=True)
        assert calls[4] == call(
            ["gh", "pr", "create", "--title", RELEASE.title, "--body", f"Source: {RELEASE.url}", "--head", branch, "--base", "main"],
            cwd="/repo", check=True, capture_output=True, text=True,
        )
        assert calls[5] == call(["git", "checkout", "main"], cwd="/repo", check=True)
```

- [ ] **Step 10: 테스트 실패 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: FAIL

- [ ] **Step 11: `create_draft_pr` 구현**

Step 9 테스트의 호출 순서 그대로 구현하고, `gh pr create` 결과의 `stdout.strip().splitlines()[-1]`을 PR URL로 반환한다.

- [ ] **Step 12: 테스트 통과 확인**

Run: `pytest tests/test_github_ops.py -v`
Expected: PASS (전체)

- [ ] **Step 13: Commit**

```bash
git add src/github_ops.py tests/test_github_ops.py
git commit -m "feat: commit state and open per-release draft PRs via git/gh"
```

---

## Task 6: 메인 오케스트레이션

**Files:**
- Create: `src/main.py`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: 전부 (Task 1~5) — `scraper.fetch_press_releases`, `scraper.fetch`, `scraper.parse_article_body`, `state.load_state/save_state/is_new/mark_seen/set_pr_url`, `drafter.generate_draft`, `pipeline.draft_filename/render_draft_file`, `github_ops.create_draft_pr/commit_and_push_state`
- Produces: `main.find_new_releases(releases: list[PressRelease], state: dict) -> list[PressRelease]`, `main.run() -> None`. `main.py`는 `from src.models import PressRelease`로 임포트해 `main.PressRelease`로 노출한다(테스트가 이를 사용한다).

**필요한 임포트 (테스트가 `src.main.<모듈>.<함수>` 경로로 patch하므로 그대로 따라야 한다):**
`import anthropic`, `import src.scraper as scraper`, `import src.drafter as drafter`, `import src.pipeline as pipeline`, `import src.github_ops as github_ops`, `import src.state as state_store`, `from src.models import PressRelease`.

**주의 (이름 충돌 방지):** `find_new_releases`와 `run()` 모두 "현재까지 처리한 상태"를 담는 지역 변수/매개변수 이름으로 `state`(dict)를 쓴다. 따라서 Task 2의 `state` 모듈은 `import src.state as state_store`로 임포트하고, 호출은 전부 `state_store.load_state(...)`, `state_store.is_new(state, url)`, `state_store.mark_seen(state, ...)`, `state_store.set_pr_url(state, ...)`, `state_store.save_state(path, state)` 형태로 쓴다 — 모듈 이름과 변수 이름을 그대로 겹치게 임포트하면 `state = state.load_state(...)` 같은 줄에서 `UnboundLocalError`가 난다.

**`run()`의 처리 순서 (보도자료 1건당, 실패해도 다음 건으로 계속 진행):**

1. `state = state_store.load_state("state/seen.json")`
2. `releases, skipped_cards = scraper.fetch_press_releases()`; `had_failure = skipped_cards > 0` (건너뛴 카드가 있으면 경고를 출력하고, 새 보도자료 처리는 계속하되 실행은 실패로 끝낸다)
3. `new_releases = find_new_releases(releases, state)`; 비어 있으면 `1 if had_failure else 0`을 반환하고 종료
4. `style_samples`를 `references/*.md` 파일들에서 읽어온다 (정렬된 순서)
5. `client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])`
6. 각 `release`마다:
   a. `try:` 기사 본문을 `scraper.parse_article_body(scraper.fetch(release.url))`로 가져오고, `drafter.generate_draft(release, article_body, style_samples, client)`로 초안 생성
   b. 초안을 `pipeline.render_draft_file`로 렌더링해 `pipeline.draft_filename(release)` 경로에 쓴다 (디렉터리 없으면 생성)
   c. `state_store.mark_seen(state, release, seen_at=<현재 UTC ISO 시각>)`; `state_store.save_state("state/seen.json", state)`; `github_ops.commit_and_push_state(repo_dir, "state/seen.json", f"chore: record seen press release: {release.title}")`
   d. `pr_url = github_ops.create_draft_pr(release, 초안경로, repo_dir)`; `state_store.set_pr_url(state, release.url, pr_url)`; `state_store.save_state("state/seen.json", state)`; `github_ops.commit_and_push_state(repo_dir, "state/seen.json", f"chore: record PR link for {release.title}")`
   e. `except Exception as exc:` 에러를 로그하고(`print`로 충분) 다음 release로 계속 진행 — 6-a에서 예외가 나면 6-c를 건너뛰므로 상태에 기록되지 않아 다음 실행에 재시도된다. 6-d에서 예외가 나면 이미 6-c에서 "seen"은 기록돼 있으므로 PR만 재시도가 필요하다는 것을 로그에 남긴다.

- [ ] **Step 1: 실패하는 테스트 작성 — `find_new_releases`**

```python
# tests/test_main.py
from src.models import PressRelease
from src.main import find_new_releases

def test_find_new_releases_excludes_urls_already_in_state():
    releases = [
        PressRelease(title="A", url="https://a/", date="2026-01-01", excerpt=""),
        PressRelease(title="B", url="https://b/", date="2026-01-02", excerpt=""),
    ]
    state = {"https://a/": {}}
    assert find_new_releases(releases, state) == [releases[1]]
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pytest tests/test_main.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `find_new_releases` 구현**

`[r for r in releases if state_store.is_new(state, r.url)]` (여기서 `state`는 함수의 두 번째 매개변수 이름이고, `state_store`는 Task 2 모듈의 임포트 별칭이다 — 위 "이름 충돌 방지" 주의 참고)

- [ ] **Step 4: 테스트 통과 확인**

Run: `pytest tests/test_main.py -v`
Expected: PASS

- [ ] **Step 5: 실패하는 테스트 작성 — `run()`의 정상 경로 (1건 성공)**

```python
# tests/test_main.py (계속)
from unittest.mock import patch, MagicMock
import json
from src import main

def test_run_processes_one_new_release_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 0)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", return_value="초안"), \
         patch("src.main.github_ops.commit_and_push_state") as mock_commit, \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/1") as mock_pr, \
         patch("src.main.anthropic.Anthropic") as mock_client_cls:

        main.run()

    state = json.loads((tmp_path / "state" / "seen.json").read_text(encoding="utf-8"))
    assert state["https://x/release/"]["pr_url"] == "https://github.com/org/repo/pull/1"
    assert mock_commit.call_count == 2
    mock_pr.assert_called_once()
    assert (tmp_path / "drafts" / "2026-12-01-t.md").exists()
```

- [ ] **Step 6: 테스트 실패 확인**

Run: `pytest tests/test_main.py -v`
Expected: FAIL (`main.run` 미구현)

- [ ] **Step 7: `run()` 구현**

위에 서술한 처리 순서(1~6)를 그대로 구현한다. `repo_dir = os.getcwd()`를 사용한다.

- [ ] **Step 8: 테스트 통과 확인**

Run: `pytest tests/test_main.py -v`
Expected: PASS

- [ ] **Step 9: 실패하는 테스트 작성 — 한 건 실패해도 나머지는 계속 처리 (Review Focus)**

```python
def test_run_continues_after_one_release_fails_to_draft(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text("{}", encoding="utf-8")
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "sample.md").write_text("샘플 글", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    failing = main.PressRelease(title="Fail", url="https://x/fail/", date="2026-12-01", excerpt="e")
    ok = main.PressRelease(title="Ok", url="https://x/ok/", date="2026-12-02", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([failing, ok], 0)), \
         patch("src.main.scraper.fetch", return_value="<html></html>"), \
         patch("src.main.scraper.parse_article_body", return_value="본문"), \
         patch("src.main.drafter.generate_draft", side_effect=[RuntimeError("API down"), "초안"]), \
         patch("src.main.github_ops.commit_and_push_state"), \
         patch("src.main.github_ops.create_draft_pr", return_value="https://github.com/org/repo/pull/2"), \
         patch("src.main.anthropic.Anthropic"):

        main.run()

    state = json.loads((tmp_path / "state" / "seen.json").read_text(encoding="utf-8"))
    assert "https://x/fail/" not in state
    assert state["https://x/ok/"]["pr_url"] == "https://github.com/org/repo/pull/2"
```

- [ ] **Step 10: 테스트 실패 확인**

Run: `pytest tests/test_main.py -v`
Expected: FAIL (예외가 전체 실행을 중단시킴)

- [ ] **Step 11: `run()`에 per-release try/except 추가**

처리 순서 6단계를 `try/except Exception`으로 감싸 한 건의 실패가 나머지 건을 막지 않게 한다.

- [ ] **Step 12: 테스트 통과 확인**

Run: `pytest tests/test_main.py -v`
Expected: PASS (전체)

- [ ] **Step 13: 빈 결과 테스트 추가 (Review Focus)**

```python
def test_run_does_nothing_when_no_new_releases(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "seen.json").write_text(
        json.dumps({"https://x/release/": {"title": "T", "date": "2026-12-01", "seen_at": "s", "pr_url": None}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    release = main.PressRelease(title="T", url="https://x/release/", date="2026-12-01", excerpt="e")

    with patch("src.main.scraper.fetch_press_releases", return_value=([release], 0)), \
         patch("src.main.github_ops.commit_and_push_state") as mock_commit, \
         patch("src.main.github_ops.create_draft_pr") as mock_pr:
        main.run()

    mock_commit.assert_not_called()
    mock_pr.assert_not_called()
```

Run: `pytest tests/test_main.py -v` — Expected: PASS (전체, 이미 3단계에서 빈 리스트면 조기 종료하도록 구현했어야 함 — 안 되어 있다면 지금 추가)

- [ ] **Step 14: Commit**

```bash
git add src/main.py tests/test_main.py
git commit -m "feat: orchestrate newsroom scan, draft generation, and PR creation"
```

---

## Task 7: GitHub Actions 워크플로 및 설정 문서

**Files:**
- Create: `.github/workflows/check-newsroom.yml`
- Create: `README.md`
- Create: `references/README.md`
- Create: `references/sample-1.md` (placeholder)
- Create: `state/seen.json` (초기값 `{}`, 아직 없다면)
- Create: `drafts/.gitkeep`

**Interfaces:**
- Consumes: `src/main.py`의 `run()` (Task 6) — `python -m src.main`으로 실행 가능해야 한다.

- [ ] **Step 1: `.github/workflows/check-newsroom.yml` 작성**

매일 1회 cron 트리거, `ubuntu-latest`, 권한 `contents: write`와 `pull-requests: write`. 단계: checkout(사용자 자격으로 커밋/푸시 가능해야 하므로 `persist-credentials: true`, 기본값 유지), `actions/setup-python@v5`(`python-version: "3.12"`), `pip install -r requirements.txt`, git 사용자 설정(`git config user.name "github-actions[bot]"`, `git config user.email "github-actions[bot]@users.noreply.github.com"`), `gh`가 `GITHUB_TOKEN`을 쓰도록 `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`과 `ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}`를 env로 전달, `python -m src.main` 실행.

- [ ] **Step 2: YAML 문법 검증**

Run: `python -c "import yaml; yaml.safe_load(open('.github/workflows/check-newsroom.yml', encoding='utf-8'))"`
Expected: 예외 없이 종료 (PyYAML이 없으면 `pip install pyyaml`로 임시 설치 후 실행)

- [ ] **Step 3: `references/README.md`와 `references/sample-1.md` 작성**

`references/README.md`에 "이 폴더의 `*.md` 파일은 초안 생성 시 톤/구조 참고자료로 쓰인다. efrikia 블로그의 실제 게시물 3~5개를 본문만 넣어 교체하라"는 안내를 적는다. `references/sample-1.md`는 실제 운영 전 반드시 교체해야 하는 placeholder임을 파일 맨 위에 적어둔다.

- [ ] **Step 4: `state/seen.json` 초기 파일과 `drafts/.gitkeep` 생성**

`state/seen.json` 내용은 `{}`. `drafts/.gitkeep`은 빈 파일(디렉터리를 git에 유지하기 위함).

- [ ] **Step 5: `README.md` 작성**

다음을 포함: (1) 이 프로젝트의 목적 한 줄 요약과 설계 문서 링크, (2) 최초 설정 — GitHub 저장소 시크릿에 `ANTHROPIC_API_KEY` 등록, `references/*.md`를 실제 efrikia 글로 교체, (3) 로컬 테스트 방법 — `pip install -r requirements.txt && pytest` 그리고 `ANTHROPIC_API_KEY=... python -m src.main`, (4) 운영 흐름 — 매일 실행되며 신규 보도자료마다 PR이 생성되니 PR을 검토해 수정 후 머지하고, 최종 발행은 티스토리에 직접 수동으로 한다는 점.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/check-newsroom.yml README.md references/README.md references/sample-1.md state/seen.json drafts/.gitkeep
git commit -m "chore: add daily workflow and setup docs"
```
