# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Automation pipeline that scrapes Hammerspace's newsroom press releases (`https://hammerspace.com/news-room/`), drafts a Korean-language blog post for each new one via the Claude API, and opens a GitHub PR per release for (주)이프리키아테크놀로지's tech blog. The blog itself is a Hugo site in `site/` (own theme in `site/themes/efrikia`), deployed to GitHub Pages by `.github/workflows/pages.yml` when the PR is merged to `main`, so merging = publishing. The old efrikia.tistory.com blog runs in parallel, but only by hand: Tistory's Open API was shut down in Feb 2024, so humans post a short summary there with a link back. Full design rationale and decisions: `docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md`; the implementation plan (with exact interfaces per module): `docs/superpowers/plans/2026-12-02-hammerspace-blog-draft-automation.md`.

## Commands

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# .venv/bin/python -m pip install -r requirements.txt         # macOS/Linux

pytest                              # whole suite (pyproject.toml sets pythonpath=["."])
pytest tests/test_main.py -v        # one file
pytest tests/test_main.py::test_run_continues_after_one_release_fails_to_draft -v  # one test

ANTHROPIC_API_KEY=... python -m src.main   # run the real pipeline (scrapes live, calls Claude, commits/pushes, opens PRs)

hugo server -s site -D                     # preview the site incl. draft posts at http://localhost:1313/
hugo --minify --panicOnWarning -s site     # what CI runs; must be warning-free
```

Hugo must be the **extended** build at the version pinned in `site/tools-versions.env` (CI downloads exactly that and checks its SHA-256). When bumping Hugo, re-run the `--panicOnWarning` build locally first: Hugo reports deprecations as warnings, and CI turns them into failures (e.g. `.Params.draft` had to become `.Draft`).

`python -m src.main` requires `git` and the `gh` CLI on PATH and a configured git identity/remote — it commits state and pushes branches for real. `ANTHROPIC_API_KEY` is a separate credential from a claude.ai subscription (console.anthropic.com, usage-based billing).

## Architecture

Module boundary (see the plan doc for exact signatures): `src/scraper.py` (HTTP fetch + HTML parsing of the newsroom listing and article pages, pure BeautifulSoup selectors, no network mocking needed since `fetch()` is a thin wrapper) → `src/drafter.py` (builds the Claude prompt and calls `client.messages.create`) → `src/pipeline.py` (slug/filename/front-matter rendering, pure functions) → `src/github_ops.py` (every git/gh operation goes through `subprocess.run`, nothing else) → `src/state.py` (the `state/seen.json` ledger) are all orchestrated by `src/main.py:run()`.

**State ledger semantics** (spans `main.py`, `state.py`, `github_ops.py` — read all three before changing the pipeline flow): a release is marked "seen" in `state/seen.json` only *after* its draft is successfully generated, and that commit lands directly on `main` *before* `create_draft_pr` is attempted — independent of whether the PR step succeeds. This is deliberate: it prevents ever re-running the (costly) Claude API call for the same release, at the cost that a failed `gh pr create` needs a human to delete the entry from `state/seen.json` to retry (see README's recovery note). `pr_url` is written in a second, separate commit after the PR is created.

**Per-release failure isolation**: `run()` processes each new release in its own `try/except` so one bad release (scrape failure, API error, git/gh failure) doesn't abort the rest of the batch. `run()` returns `1` if any release failed, or if `scraper.fetch_press_releases()` reported any skipped listing card (bad date, missing element or `href`; it returns `(releases, skipped)`), and `0` otherwise; `src/main.py`'s `__main__` guard does `raise SystemExit(run())` so a partially-failed run shows red in GitHub Actions rather than a silent green no-op — don't remove that guard or revert to `return None`.

**Claude API specifics** (`src/drafter.py`): model is `claude-sonnet-5`, which runs adaptive thinking by default and rejects `temperature`/`top_p`/`top_k` (400) — `generate_draft` reads the response by filtering `response.content` for `block.type == "text"`, never `content[0]`, because the first block can be a `thinking` block.

**`create_draft_pr`** (`src/github_ops.py`) checks out a per-release branch and restores `base_branch` in a `finally`, so a failed `git push`/`gh pr create` never leaves the repo stuck on the draft branch for the next release in the same run.

`.github/workflows/check-newsroom.yml` runs `python -m src.main` on a daily cron. For `gh pr create` to succeed there, the repo needs **Settings → Actions → General → "Allow GitHub Actions to create and approve pull requests"** enabled (documented in README.md).

**Draft → Hugo post**: `pipeline.draft_filename` writes to `site/content/blog/YYYY-MM-DD-slug.md`. The Hugo config takes the post date and URL slug from that filename (`[frontmatter] date = [":default", ":filename"]`, permalink `/blog/:year/:month/:day/:slugorfilename/`), so `render_draft_file` must **not** write a `date` field (that would keep the date prefix in the slug). It writes `title`, optional `tags`, `source_url` and `source_date`. Claude's draft begins with a `태그: a, b, c` line and then a `# 제목` line. `main.run()` strips them in that order: `split_tags` first, then `split_title`. The title goes into front matter, and the `#` line is removed because the theme renders the title in the cover banner.

**Tags**: `data/tags.txt` is the canonical tag list (one per line, `#` comments), passed into the prompt by `run()`. The prompt also enforces writing conventions borrowed from gluesys's tech blog:
- formal register
- `약어(Full Name, 이하 X)` on first use of an abbreviation
- closing `## 마치며` / `## 참고` / `## 주석` sections
- the glossary as plain bullets, not `[^1]` footnotes, so the text can still be pasted into Tistory

**Theme** (`site/themes/efrikia/`): written from scratch, with no external CSS or JS libraries. Its layout ideas (hero, card grid, cover banner, sticky TOC, series box) were taken from gluesys's TECH-G blog, whose repo has no license, so never copy code or assets from `reference/tech-blog`.
- **Templates:** they use Hugo's current layout names: `home.html`, `page.html`, `blog/page.html` for posts, `section.html`, `taxonomy.html`, `term.html`, `search.html`, `home.json`, partials in `_partials/`, and hooks in `_markup/`.
- **Search:** `home.json` emits the search index. `assets/js/search.js` filters it client-side, so there is no Pagefind or other service.
- **Styles and scripts:** colors are the `--brand-*`/`--accent` tokens at the top of `assets/css/main.css`. `syntax.css` is generated by `hugo gen chromastyles --style=github-dark`. `assets/js/main.js` handles the theme toggle, copy buttons, image zoom, and TOC highlight.
- **Covers:** a post's cover is `.Params.cover`, falling back to `params.defaultCover` (SVG) on the page. The `og:image` share preview falls back to `params.shareImage` instead, a 1200x630 PNG, because KakaoTalk and Facebook don't render SVG. Regenerate that PNG by taking a 1200x630 headless-Chrome screenshot of `site/design/share-image.html`. `site/design/` is not a Hugo directory, so it is never published.
- **Site URLs:** the site must work both at a domain root and under a subpath (`https://<account>.github.io/<repo>/` before a custom domain is set). Hugo's `relURL`/`absURL` treat input that starts with `/` as host-root and drop the subpath, so pass site paths (covers, `![](/images/…)`) through `partial "site-url.html"` (add `| absURL` for absolute). `_markup/render-link.html` is Hugo's embedded link hook (page refs like `/blog/2026-12-10-slug.md`, `#frag`, unsafe-scheme blocking) with `site-url.html` only as the fallback for paths that are not a page or resource (e.g. `/index.xml`); keep it in step with Hugo's embedded hook when bumping Hugo, and keep its Apache-2.0 header and the entry in `THIRD_PARTY_NOTICES.md` (license text in `LICENSES/`). Record any other code copied or generated from a licensed project in `THIRD_PARTY_NOTICES.md` with its license text in `LICENSES/`; copied files also get a header like `render-link.html`, generated files (e.g. `syntax.css` from Chroma, MIT) only the notices entry, since regenerating overwrites any header. When bumping Hugo, update the versions and links in that file and in the `render-link.html` header too. Also link home with `site.Home.RelPermalink`, and use paths relative to the CSS file inside `main.css`. Never write `"/" | relURL`.
- **Series:** they are a taxonomy (`series: ["…"]` in front matter), ordered by date.
- **Config:** `hugo.toml` sets `defaultContentLanguage = "ko"` (for `lang=ko` and Korean date formats), `hasCJKLanguage` (for reading time), and `capitalizeListTitles = false` (otherwise the tag `pNFS` renders as `PNFS`).
- **Samples:** `site/content/blog/*sample*.md` are hand-written `draft: true` layout samples and are never published.

`pages.yml` overrides `baseURL` with the Pages URL from `actions/configure-pages`, so the custom domain lives only in repo Settings → Pages. It is not in `hugo.toml`, and `site/static/CNAME` is not used.

`references/*.md` are style exemplars read by `run()` and interpolated into the drafting prompt; `references/sample-1.md` is a placeholder that must be replaced with real efrikia posts before a production run (see `references/README.md`).

## Review pipeline (local → CI)

Every change follows this order:

1. Edit code → 2. run `pytest` (must stay green; tests never hit the network — mock `subprocess.run`, the Anthropic client and `fetch`)
3. Review with the `code-reviewer` subagent (`.claude/agents/code-reviewer.md`) and fix every `[필수]` finding
4. Update docs that the change touches (README.md, this file, the spec/plan docs)
5. Commit — a PreToolUse hook (`.claude/hooks/pre-commit-check.sh`) re-runs pytest, plus `hugo --panicOnWarning -s site` when `site/` changed and `hugo` is on PATH, and blocks the commit on failure
6. Push and open a PR with `gh pr create`; `.github/workflows/claude-review.yml` posts an automated review (inline comments + summary) on the PR
7. Read the review (`gh pr view <n> --comments`), fix, commit, push — each push re-runs the review

Draft PRs opened by `check-newsroom.yml` with `GITHUB_TOKEN` do not trigger `pull_request` workflows (same limitation as `pages.yml`), so they get no automated review until a human pushes a commit to the draft branch.
