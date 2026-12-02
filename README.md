# Hammerspace 블로그 초안 자동화

Hammerspace 뉴스룸의 보도자료를 매일 자동으로 감지해, efrikia 블로그용 한글 초안을 생성하고
GitHub PR로 올리는 자동화 파이프라인이다. 설계 배경과 결정 사항은
[`docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md`](docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md)에
있다.

## 최초 설정

1. GitHub 저장소 시크릿에 `ANTHROPIC_API_KEY`를 등록한다. (claude.ai 구독 계정과는 별도로
   [console.anthropic.com](https://console.anthropic.com)에서 발급받는 사용량 기반 과금 키다.)
2. `references/*.md`를 efrikia 블로그의 실제 게시물 3~5개로 교체한다. (`references/README.md` 참고)
3. 저장소 **Settings → Actions → General → Workflow permissions**에서
   "Allow GitHub Actions to create and approve pull requests"를 켠다. 꺼져 있으면
   `gh pr create`가 403으로 실패하고, 해당 보도자료는 다음 실행에 자동으로 재시도되지 않는다
   — `state/seen.json`에서 해당 URL을 수동으로 지우고 다시 실행해야 한다.

## 로컬 테스트

```bash
pip install -r requirements.txt
pytest

ANTHROPIC_API_KEY=... python -m src.main
```

## 운영 흐름

매일 한 번 GitHub Actions가 실행되어 Hammerspace 뉴스룸을 확인한다. 신규 보도자료가 있으면
보도자료마다 별도 PR이 생성된다. PR을 검토·수정한 뒤 머지하고, 최종 발행(티스토리 업로드)은
사람이 직접 한다 — 티스토리 Open API가 종료되어 자동 발행은 지원하지 않는다.
