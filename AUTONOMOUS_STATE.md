# GeoVeriBench 3-hour autonomous creator sprint

Window: 2026-12-18 16:40–19:40 Asia/Shanghai (expires 3 hours after creation).
Main line: AI company portfolio; domain: mineralogy / petrology / ore deposits; aesthetic bar: top-tier.

## Rules for every run

1. Read `D:\OP1\SESSION_MEMORY.md`, this file, and `git -C D:\beici-repos\geoveribench status/log`.
2. Do ONE bounded increment (target 10–15 min of work), test it, commit and push if green.
3. Never fabricate results, citations, users, or publication claims. No credentials/tokens in output.
4. Update the log below with date/time, commit, files, verification, next step.
5. External publishing (GitHub release/Pages/dev.to/Hashnode) only after verification and never duplicate.
6. Keep UTF-8 files via write/edit tools; PowerShell here-strings corrupt Chinese.

## Checklist (do in order; skip completed, mark honestly)

- [x] GVB-0: initial commit, tests green, GitHub repo public, CI green
- [x] GVB-1: real baseline evaluation v0.1 on at least 2 models × all 12 tasks; commit `results/`; truthful table in README
- [x] GVB-2: world-class visual landing/benchmark site in `site/` (open editorial design, typography, responsive, accessible, no AI-slop, real data only); enable GitHub Pages; verify live URL
- [x] GVB-3: README hero + clean badges + crisp task/leaderboard tables; release v0.1.0 with notes and tags
- [ ] GVB-4: companion `claimforge` MCP / agent-skill integration proposal or wrapper in repo; test; document honestly
- [ ] GVB-5: launch article (dev.to via browser; cross-post Hashnode with canonical) about verifiable geoscience AI benchmark; verify live and update profile README link if appropriate
- [ ] GVB-6: final 3-hour report: what shipped, real numbers, links, remaining gaps

## Log

- 2026-12-18 16:40 — Scaffold created locally: package, 12 tasks × 3 tracks, deterministic graders, opencode/openai adapters, MCP stdio server, tests, CI, README, state file. Next: run pytest, init git, create GitHub repo, push, verify CI.
- 2026-12-18 16:42 — GVB-0 done. Commit `f3c0faf`; 29 tests passed; GitHub repo public https://github.com/beici-dev/geoveribench; first CI run success (workflow `ci`, push `f3c0faf`). Automation `aut_28850a996001N7yXDMDI1W5R3j` active: every 20 min, 17:01–19:41 Asia/Shanghai. Next: GVB-1 real baseline evaluation (2 models × 12 tasks).
- 2026-12-18 18:12 — GVB-1 in progress: added concurrency/timeout options to runner/CLI and `scripts/render_results.py`; 29 tests still pass. Launched robust sequential-ish baseline (`deepseek-v4.1-flash#high`, `glm-5.3#high`; concurrency=2, per-call timeout=180s) in background shell `sh_288a108ed001gfXAgWVNy1EsGP` (PID 16628). Earlier concurrent/timeout runs were discarded (not committed). Next: when background finishes, inspect real results, commit `results/` + README table, then GVB-2.
- 2026-12-18 18:23 — While GVB-1 baseline continues in background, created GVB-2 site skeleton: `site/index.html`, `style.css`, `app.js`, `favicon.svg`, `.nojekyll`, plus `scripts/build_site_data.py` (builds `site/data.json` from real committed results; no fake numbers). Site is a self-contained editorial design with responsive layout, dark/light tokens, accessible skip/nav, real task index, deterministic benchmark table/chart. Still pending: baseline data injection, visual render check, Pages enablement + live URL verification.
- 2026-12-18 18:25 — GVB-1 done. Committed real baseline: `results/run_20261218-182433.json` (24 attempts, 2 models × 12 tasks), `results/leaderboard.json`, `results/BASELINE.md`, `site/data.json`, README baseline table. Results: `opencode-go/glm-5.3#high` overall 0.618 (mineralogy 0.500, petrology 0.854, ore-deposits 0.500; 4 errors: 2 timeouts + 2 transient HTTP 404); `opencode-go/deepseek-v4.1-flash#high` overall 0.417 (0.250 / 0.500 / 0.500; 4 timeouts). All errors kept in denominator and documented; single-run snapshot not a ranking. GVB-2 site skeleton + real `site/data.json` ready for visual check + Pages enablement. Next: GVB-2 live site verification + Pages.
- 2026-12-18 18:52 — GVB-2 progress: visual audit caught three real defects and fixed them: (1) `.reveal` default opacity prevented below-fold content from showing reliably; changed to visible-by-default with hero-only motion; (2) `.track` CSS class collided with task-table track cells, making rows 230 px tall; scoped `.index .track` and rows are now 49 px; (3) `#track-chart` was nested inside cleared `#leaderboard`, so chart vanished; made sibling and verified chart has 5 children; also fixed CSS `min(calc(...))` wrap width. Verified in real Chrome emulation: desktop 1440×..., mobile 390×844 no horizontal overflow, 12 task rows, both light and dark themes checked. Added `.github/workflows/pages.yml`; enabled GitHub Pages with `build_type=workflow`; target URL https://beici-dev.github.io/geoveribench/. Pushing now to trigger deploy and verify live URL.
- 2026-12-18 18:56 — GVB-2 done. Commit `c194302` + state update; Pages workflow run `50279046901` completed success (all steps). Live site verified: https://beici-dev.github.io/geoveribench/ HTTP 200, len 17,696; live `data.json` HTTP 200 with 12 tasks and 2 baseline models. Layout visually audited in real Chrome (desktop 1440, mobile 390, light+dark) after fixes; local preview server/tab cleanup next. Next: GVB-3 README hero/badges/tables + v0.1.0 release.
- 2026-12-18 18:51 — GVB-3 done. Commit `311d127`: README hero with 6 live badges (CI, Pages, Release, License, Python 3.10+, 12 tasks · 3 tracks), live site/repo/release links, honest one-line thesis, 12-row task inventory with upstream source/license, baseline table refined to `Errors (timeout / HTTP)` with 2/2 vs 4/0 breakdown and clarified HTTP 404 harness note; added `CHANGELOG.md` (v0.1.0 notes with baseline snapshot, limitations, provenance). Added annotated tag `v0.1.0` pointing to `311d127`, pushed main + tag. GitHub Release published: https://github.com/beici-dev/geoveribench/releases/tag/v0.1.0 (not draft/prerelease; body 2,631 chars contains the caveat and real numbers); release page HTTP 200; repo homepage set to https://beici-dev.github.io/geoveribench/; CI run `50279674684` on `311d127` success; 29 tests passed; all badge URLs HTTP 200. Next: GVB-4 claimforge MCP / agent-skill companion integration.
