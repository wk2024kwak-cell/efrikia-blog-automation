# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Automation pipeline that scrapes Hammerspace's newsroom press releases (`https://hammerspace.com/news-room/`), drafts a Korean-language blog post for each new one via the Claude API, and opens a GitHub PR per release for (주)이프리키아테크놀로지's tech blog. The blog itself is a Hugo site in `site/` (PaperMod theme), deployed to GitHub Pages by `.github/workflows/pages.yml` when the PR is merged to `main`, so merging = publishing. The old efrikia.tistory.com blog runs in parallel, but only by hand: Tistory's Open API was shut down in Feb 2024, so humans post a short summary there with a link back. Full design rationale and decisions: `docs/superpowers/specs/2026-12-02-hammerspace-blog-draft-automation-design.md`; the implementation plan (with exact interfaces per module): `docs/superpowers/plans/2026-12-02-hammerspace-blog-draft-automation.md`.

## Commands

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# .venv/bin/python -m pip install -r requirements.txt         # macOS/Linux

pytest                              # whole suite (pyproject.toml sets pythonpath=["."])
pytest tests/test_main.py -v        # one file
pytest tests/test_main.py::test_run_continues_after_one_release_fails_to_draft -v  # one test

ANTHROPIC_API_KEY=... python -m src.main   # run the real pipeline (scrapes live, calls Claude, commits/pushes, opens PRs)

git submodule update --init                # PaperMod theme at site/themes/PaperMod
hugo server -s site -D                     # preview the site incl. draft posts at http://localhost:1313/
hugo --minify --panicOnWarning -s site     # what CI runs; must be warning-free
```

Hugo must be the **extended** build at the version pinned in `site/tools-versions.env` (CI downloads exactly that and checks its SHA-256). PaperMod is a git submodule pinned to a master commit, because the v8.0 tag fails to build on Hugo 0.172 (`get-page-images` partial not found). When bumping either Hugo or the theme, re-run the `--panicOnWarning` build locally first.

`python -m src.main` requires `git` and the `gh` CLI on PATH and a configured git identity/remote — it commits state and pushes branches for real. `ANTHROPIC_API_KEY` is a separate credential from a claude.ai subscription (console.anthropic.com, usage-based billing).

## Architecture

Module boundary (see the plan doc for exact signatures): `src/scraper.py` (HTTP fetch + HTML parsing of the newsroom listing and article pages, pure BeautifulSoup selectors, no network mocking needed since `fetch()` is a thin wrapper) → `src/drafter.py` (builds the Claude prompt and calls `client.messages.create`) → `src/pipeline.py` (slug/filename/front-matter rendering, pure functions) → `src/github_ops.py` (every git/gh operation goes through `subprocess.run`, nothing else) → `src/state.py` (the `state/seen.json` ledger) are all orchestrated by `src/main.py:run()`.

**State ledger semantics** (spans `main.py`, `state.py`, `github_ops.py` — read all three before changing the pipeline flow): a release is marked "seen" in `state/seen.json` only *after* its draft is successfully generated, and that commit lands directly on `main` *before* `create_draft_pr` is attempted — independent of whether the PR step succeeds. This is deliberate: it prevents ever re-running the (costly) Claude API call for the same release, at the cost that a failed `gh pr create` needs a human to delete the entry from `state/seen.json` to retry (see README's recovery note). `pr_url` is written in a second, separate commit after the PR is created.

**Per-release failure isolation**: `run()` processes each new release in its own `try/except` so one bad release (scrape failure, API error, git/gh failure) doesn't abort the rest of the batch. `run()` returns `1` if any release failed and `0` otherwise; `src/main.py`'s `__main__` guard does `raise SystemExit(run())` so a partially-failed run shows red in GitHub Actions rather than a silent green no-op — don't remove that guard or revert to `return None`.

**Claude API specifics** (`src/drafter.py`): model is `claude-sonnet-5`, which runs adaptive thinking by default and rejects `temperature`/`top_p`/`top_k` (400) — `generate_draft` reads the response by filtering `response.content` for `block.type == "text"`, never `content[0]`, because the first block can be a `thinking` block.

**`create_draft_pr`** (`src/github_ops.py`) checks out a per-release branch and restores `base_branch` in a `finally`, so a failed `git push`/`gh pr create` never leaves the repo stuck on the draft branch for the next release in the same run.

`.github/workflows/check-newsroom.yml` runs `python -m src.main` on a daily cron. For `gh pr create` to succeed there, the repo needs **Settings → Actions → General → "Allow GitHub Actions to create and approve pull requests"** enabled (documented in README.md).

**Draft → Hugo post**: `pipeline.draft_filename` writes to `site/content/blog/YYYY-MM-DD-slug.md`. The Hugo config takes the post date and URL slug from that filename (`[frontmatter] date = [":default", ":filename"]`, permalink `/blog/:year/:month/:day/:slugorfilename/`), so `render_draft_file` must **not** write a `date` field (that would keep the date prefix in the slug). It writes `title`, optional `tags`, `source_url` and `source_date`. Claude's draft begins with a `태그: a, b, c` line and then a `# 제목` line. `main.run()` strips them in that order: `split_tags` first, then `split_title`. The title goes into front matter, and the `#` line is removed because PaperMod renders the title itself.

**Tags**: `data/tags.txt` is the canonical tag list (one per line, `#` comments), passed into the prompt by `run()`. The prompt also enforces writing conventions borrowed from gluesys's tech blog:
- formal register
- `약어(Full Name, 이하 X)` on first use of an abbreviation
- closing `## 마치며` / `## 참고` / `## 주석` sections
- the glossary as plain bullets, not `[^1]` footnotes, so the text can still be pasted into Tistory

**Site layout**: `site/hugo.toml` sets `defaultContentLanguage = "ko"`, which gives `lang=ko` and the Korean theme strings. `site/layouts/partials/extend_footer.html` is the only theme override, a contact CTA. `site/content/blog/2026-12-01-sample-*.md` is a hand-written `draft: true` layout sample, so it is never published.

`pages.yml` overrides `baseURL` with the Pages URL from `actions/configure-pages`, so the custom domain lives only in repo Settings → Pages. It is not in `hugo.toml`, and `site/static/CNAME` is not used.

`references/*.md` are style exemplars read by `run()` and interpolated into the drafting prompt; `references/sample-1.md` is a placeholder that must be replaced with real efrikia posts before a production run (see `references/README.md`).
