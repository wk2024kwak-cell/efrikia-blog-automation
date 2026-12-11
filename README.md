# Hammerspace 블로그 초안 자동화

Hammerspace 뉴스룸의 보도자료를 매일 자동으로 감지해 efrikia 기술 블로그용 한글 초안을 생성하고,
GitHub PR로 올리는 자동화 파이프라인이다. 블로그 사이트(Hugo + 자체 테마 `site/themes/efrikia`)도 이 저장소의 `site/`에 있다.
PR을 머지하면 GitHub Pages로 자동 게시된다.
설계 배경과 결정 사항은
[`docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md`](docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md)에
있다.

## 최초 설정

1. GitHub 저장소 시크릿에 `ANTHROPIC_API_KEY`를 등록한다.
   - claude.ai 구독 계정과는 별개의 키다.
   - [console.anthropic.com](https://console.anthropic.com)에서 발급받으며, 사용량에 따라 과금된다.
2. `references/*.md`를 efrikia 블로그의 실제 게시물 3~5개로 교체한다. (`references/README.md` 참고)
3. 저장소 **Settings → Actions → General → Workflow permissions**에서
   "Allow GitHub Actions to create and approve pull requests"를 켠다.
   - 꺼져 있으면 `gh pr create`가 403으로 실패한다.
   - 실패한 보도자료는 다음 실행 때 자동으로 재시도되지 않는다. `state/seen.json`에서 해당 URL을 직접 지우고 다시 실행해야 한다.
4. 블로그 사이트 게시 설정
   1. **Settings → Pages → Build and deployment → Source**를 **GitHub Actions**로 바꾼다.
      - 무료 플랜에서 Pages를 쓰려면 저장소가 public이어야 한다.
   2. 회사 DNS에 CNAME 레코드를 추가한다: `blog.<회사도메인>` → `<GitHub 계정>.github.io`
   3. **Settings → Pages → Custom domain**에 그 서브도메인을 입력하고, **Enforce HTTPS**를 켠다.
      - 사이트 주소는 이 설정에서 정해진다. 워크플로가 빌드할 때 `--baseURL`로 이 주소를 넣으므로 `site/hugo.toml`은 고칠 필요가 없다.

## 로컬 테스트

```bash
pip install -r requirements.txt
pytest

ANTHROPIC_API_KEY=... python -m src.main

hugo server -s site -D               # http://localhost:1313/ 미리보기 (-D: draft 글 포함)
```

Hugo는 extended 판을 쓰고, 버전은 `site/tools-versions.env`에 적힌 것과 맞춘다.
Hugo를 올릴 때는 `hugo -s site --panicOnWarning`으로 경고 없이 빌드되는지 먼저 확인한다.

### 글 작성 옵션 (front matter)

| 필드 | 설명 |
| --- | --- |
| `title`, `tags` | 파이프라인이 자동으로 넣는다. 태그는 `data/tags.txt`의 대표 태그를 쓴다. |
| `cover` | 커버 배너·목록 썸네일 이미지. 예: `cover: "/images/hpc-cover.jpg"` (`site/static/images/`에 파일 추가). 없으면 기본 커버를 쓴다. 가로 1440px 이상, 16:10 안팎의 가로로 긴 이미지가 어울린다. 링크 공유 미리보기에도 쓰이므로 SVG가 아닌 PNG·JPG로 넣는다(cover가 없으면 `cover-default.png`). |
| `series` | 연재 묶음. 예: `series: ["Hammerspace 기초"]`. 같은 시리즈의 글 목록 상자가 글 위에 나온다. |
| `description` | 목록·검색·공유 미리보기에 쓸 한 줄 요약(선택). 없으면 본문 앞부분을 쓴다. |
| `author` | 작성자(선택). 없으면 회사 이름. |
| `draft: true` | 머지해도 게시하지 않는다. |

본문 이미지는 `![설명](/images/x.png "그림 1. 캡션")`처럼 쓰면 가운데 정렬과 캡션이 붙는다.
화면보다 큰 이미지는 클릭하면 확대된다.

## 운영 흐름

1. 매일 한 번 GitHub Actions(`check-newsroom.yml`)가 Hammerspace 뉴스룸을 확인한다.
   - 날짜나 요소를 읽지 못한 카드가 있으면 경고(`Skipping press release card ...`)를 남기고 실행이 실패로 끝난다. 그 카드는 `state/seen.json`에 기록되지 않으므로 `src/scraper.py`의 날짜 형식(`_DATE_FORMATS`)이나 셀렉터를 고칠 때까지 매일 실패한다.
2. 신규 보도자료가 있으면 보도자료마다 별도 PR을 만든다. 초안은 `site/content/blog/YYYY-MM-DD-slug.md`에 들어간다.
3. PR에서 검토 체크리스트대로 수정한다.
   - 로컬에서 PR 브랜치를 체크아웃하고 `hugo server -s site`로 실제 모양을 확인할 수 있다.
4. 머지하면 `pages.yml`이 사이트를 빌드해 GitHub Pages에 배포한다.
   - 게시일과 URL은 파일명에서 정해진다: `/blog/YYYY/MM/DD/slug/`
   - 아직 게시하지 않을 글은 front matter에 `draft: true`를 넣고 머지한다.
5. 티스토리(efrikia.tistory.com)는 병행 운영한다.
   - 기존 글은 티스토리에 그대로 둔다.
   - 새 글이 게시되면 티스토리에는 2~3문단 요약과 "전문 보기" 링크만 올린다. 정본은 Hugo 사이트다.

참고: 봇이 `GITHUB_TOKEN`으로 연 초안 PR에서는 GitHub 정책상 `pages.yml`의 PR 빌드 검증이 돌지 않는다.
머지 후 배포는 정상 동작한다.
