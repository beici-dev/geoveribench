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
- [x] GVB-4: companion `claimforge` MCP / agent-skill integration proposal or wrapper in repo; test; document honestly
- [x] GVB-5: launch article (dev.to via browser; cross-post Hashnode with canonical) about verifiable geoscience AI benchmark; verify live and update profile README link if appropriate
- [x] GVB-6: final 3-hour report: what shipped, real numbers, links, remaining gaps

## Log

- 2026-12-18 16:40 — Scaffold created locally: package, 12 tasks × 3 tracks, deterministic graders, opencode/openai adapters, MCP stdio server, tests, CI, README, state file. Next: run pytest, init git, create GitHub repo, push, verify CI.
- 2026-12-18 16:42 — GVB-0 done. Commit `f3c0faf`; 29 tests passed; GitHub repo public https://github.com/beici-dev/geoveribench; first CI run success (workflow `ci`, push `f3c0faf`). Automation `aut_28850a996001N7yXDMDI1W5R3j` active: every 20 min, 17:01–19:41 Asia/Shanghai. Next: GVB-1 real baseline evaluation (2 models × 12 tasks).
- 2026-12-18 18:12 — GVB-1 in progress: added concurrency/timeout options to runner/CLI and `scripts/render_results.py`; 29 tests still pass. Launched robust sequential-ish baseline (`deepseek-v4.1-flash#high`, `glm-5.3#high`; concurrency=2, per-call timeout=180s) in background shell `sh_288a108ed001gfXAgWVNy1EsGP` (PID 16628). Earlier concurrent/timeout runs were discarded (not committed). Next: when background finishes, inspect real results, commit `results/` + README table, then GVB-2.
- 2026-12-18 18:23 — While GVB-1 baseline continues in background, created GVB-2 site skeleton: `site/index.html`, `style.css`, `app.js`, `favicon.svg`, `.nojekyll`, plus `scripts/build_site_data.py` (builds `site/data.json` from real committed results; no fake numbers). Site is a self-contained editorial design with responsive layout, dark/light tokens, accessible skip/nav, real task index, deterministic benchmark table/chart. Still pending: baseline data injection, visual render check, Pages enablement + live URL verification.
- 2026-12-18 18:25 — GVB-1 done. Committed real baseline: `results/run_20261218-182433.json` (24 attempts, 2 models × 12 tasks), `results/leaderboard.json`, `results/BASELINE.md`, `site/data.json`, README baseline table. Results: `opencode-go/glm-5.3#high` overall 0.618 (mineralogy 0.500, petrology 0.854, ore-deposits 0.500; 4 errors: 2 timeouts + 2 transient HTTP 404); `opencode-go/deepseek-v4.1-flash#high` overall 0.417 (0.250 / 0.500 / 0.500; 4 timeouts). All errors kept in denominator and documented; single-run snapshot not a ranking. GVB-2 site skeleton + real `site/data.json` ready for visual check + Pages enablement. Next: GVB-2 live site verification + Pages.
- 2026-12-18 18:52 — GVB-2 progress: visual audit caught three real defects and fixed them: (1) `.reveal` default opacity prevented below-fold content from showing reliably; changed to visible-by-default with hero-only motion; (2) `.track` CSS class collided with task-table track cells, making rows 230 px tall; scoped `.index .track` and rows are now 49 px; (3) `#track-chart` was nested inside cleared `#leaderboard`, so chart vanished; made sibling and verified chart has 5 children; also fixed CSS `min(calc(...))` wrap width. Verified in real Chrome emulation: desktop 1440×..., mobile 390×844 no horizontal overflow, 12 task rows, both light and dark themes checked. Added `.github/workflows/pages.yml`; enabled GitHub Pages with `build_type=workflow`; target URL https://beici-dev.github.io/geoveribench/. Pushing now to trigger deploy and verify live URL.
- 2026-12-18 18:56 — GVB-2 done. Commit `c194302` + state update; Pages workflow run `50279046901` completed success (all steps). Live site verified: https://beici-dev.github.io/geoveribench/ HTTP 200, len 17,696; live `data.json` HTTP 200 with 12 tasks and 2 baseline models. Layout visually audited in real Chrome (desktop 1440, mobile 390, light+dark) after fixes; local preview server/tab cleanup next. Next: GVB-3 README hero/badges/tables + v0.1.0 release.
- 2026-12-18 18:51 — GVB-3 done. Commit `311d127`: README hero with 6 live badges (CI, Pages, Release, License, Python 3.10+, 12 tasks · 3 tracks), live site/repo/release links, honest one-line thesis, 12-row task inventory with upstream source/license, baseline table refined to `Errors (timeout / HTTP)` with 2/2 vs 4/0 breakdown and clarified HTTP 404 harness note; added `CHANGELOG.md` (v0.1.0 notes with baseline snapshot, limitations, provenance). Added annotated tag `v0.1.0` pointing to `311d127`, pushed main + tag. GitHub Release published: https://github.com/beici-dev/geoveribench/releases/tag/v0.1.0 (not draft/prerelease; body 2,631 chars contains the caveat and real numbers); release page HTTP 200; repo homepage set to https://beici-dev.github.io/geoveribench/; CI run `50279674684` on `311d127` success; 29 tests passed; all badge URLs HTTP 200. Next: GVB-4 claimforge MCP / agent-skill companion integration.
- 2026-12-18 19:12 — GVB-4 done. Commit `9275d55`: added `integrations/agent-skill/geoveribench/SKILL.md` + install README (OpenCode MCP config example, verbatim-score rule, warning that `grade_answer` per-check output exposes `expected` values and must not be an iterative oracle during model evaluation, snapshot caveats); added `integrations/claimforge/` with `leaderboard_manifest.py` (17 slots from `results/leaderboard.json`, source-tagged), `allowlist.txt` (model-identifier tokens `5.3`, `4.1`), `BENCHMARK_BRIEF.md`, and README documenting that claimforge v1.3.0 has no MCP server (CLI + OpenCode plugin), is AGPL-3.0-or-later and not bundled, and proves provenance not truth. Verification: full pytest without claimforge = 34 passed + 2 skipped; with local `CLAIMFORGE_CLI` (claimforge 1.3.0) = 36 passed. Live audit of `BENCHMARK_BRIEF.md` = PASS, `numbers.checked=17`, `unexplained=0`, `claims.checks=4`, `triggered=0`, exit 0; tampered `0.619` copy = REJECT (`unexplained_number` line 10), exit 1. README + CHANGELOG updated (Unreleased). Next: GVB-5 launch article on dev.to + canonical cross-post to Hashnode, verify live, then link from profile README if appropriate.
- 2026-12-18 19:33 — GVB-5 done. Drafted honest launch article in `D:\Temp\opencode\devto_geoveribench_v010.md` (8,594 chars markdown; real 12-task baseline numbers, error breakdown, claimforge 17-decimal audit, limits, links). Published original on dev.to account `@beicidev` with tags `ai`, `science`, `opensource`: https://dev.to/beicidev/a-wrong-decimal-invalidates-the-interpretation-i-built-a-deterministic-geoscience-benchmark-and-2fh7 (HTTP 200; verified title, tags, rendered body length 8,052, key strings 0.618 / 0.417 / 17 decimals / REJECT / claimforge / repo URL; no duplicate post). Cross-posted same title/body to Hashnode (Evaluation Validity publication): https://evaluation-validity.hashnode.dev/a-wrong-decimal-invalidates-the-interpretation-i-built-a-deterministic-geoscience-benchmark-and-published-the-real-numbers (HTTP 200). First publish did not persist canonical; re-opened the published post edit page, set canonical URL via real checkbox/input events, saved with Update, and re-verified public page: `<link rel="canonical">` and `og:url` both now equal the dev.to original URL; body/title intact. Profile README `D:\beici-repos\beici-dev\README.md` Writing list updated with the article link and pushed (commit `7c7eee2`). Local draft HTTP server stopped and browser tabs closed. Next: GVB-6 final 3-hour report.
- 2026-12-18 19:45 — GVB-6 done (3-hour window closed at 19:41:57). Wrote final sprint report `docs/SPRINT_2026-12-18.md`: shipped items, real baseline numbers and error breakdown, verification gate results, public links, key commits, and seven honest remaining gaps (12-task alpha / no CIs, transient HTTP 404 policy, no Zenodo DOI for GeoVeriBench, no external/peer validation, claimforge CLI-only integration, `grade_answer` debug expected exposure, reference-derivation risk). Final checks: pytest 34 passed + 2 skipped without claimforge (36 passed with local claimforge 1.3.0), CI on `a570de4` success (run `50286305905`), live site/data/release/dev.to/Hashnode all HTTP 200, site data 12 tasks + 2 models. All checklist items GVB-0..GVB-6 now complete; repository clean and synced.

## Post-sprint v0.2.0 (user-approved continuation, 2026-12-18)

User approved further quota use for repeated evaluation, authorized Zenodo publication, and asked
that external validation be solved by us without external reviewers.

- [x] Protocol v0.2: `--repeats 3`, `--retries` for HTTP transport errors only, timeout 90 s,
      95% interval across per-task means, per-task `task_stats`, error taxonomy, retry accounting,
      frozen answers for the run. `docs/PROTOCOL.md` added. Reference run:
      `results/run_20261218-222211.json` (216 attempts, 3 models × 24 tasks × 3 repeats; 1 HTTP
      transport error recovered by 1 retry; 53 final timeouts; GLM 2 extra non-error parse
      failures). Scores: hy4-flash#high 0.694 [0.520,0.869], glm-5.3#high 0.684 [0.526,0.843],
      deepseek-v4.1-flash#high 0.674 [0.494,0.853]; intervals overlap broadly, not a ranking.
      Pilot with `--retries 0` (32/216 HTTP 5xx) preserved under `results/pilots/`, not baseline.
- [x] Task set expanded from 12 to 24 (8 per track): min-005..008, pet-005..008, ore-005..008.
- [x] MCP `grade_answer` hides per-check `expected` by default; `debug=true`/`grade --debug` for
      local debugging only; skill/docs updated; tests added.
- [x] Independent validation harness `scripts/validate_references.py` (no minform/petrocalc import;
      closed-form Droop, endmembers, A/CNK, Mg#, REE, TAS, arithmetic): 34/34 checks across 18
      tasks, 24/24 references perfect, 56 discrimination mutations 0 failures, 0 structural errors.
      It found/corrected min-004 An 50.0 -> 48.508792 mol% and min-001 13eCNK Fe3/Mg# 0.878055/76.0349
      -> 0.700533/72.6609; upstream report https://github.com/beici-dev/minform/issues/1.
- [x] Validation docs/process: `VALIDATION.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/validation_report.md`;
      external human validation explicitly open (not claimed); public call issue
      https://github.com/beici-dev/geoveribench/issues/1 opened, 0 external reports at release.
- [x] Site v0.2: 24 tasks, 3 models, CI/attempts/errors; mobile table collapses CI/attempts below
      520 px; desktop 1440 + mobile 390 visual audit in dark and light themes; no horizontal overflow;
      cache-busted app.js; live site and data.json verified HTTP 200 (24 tasks, 3 models, proto 0.2);
      Pages run 50315397503 success.
- [x] claimforge adapter v0.2: 64-slot manifest, brief audit with claimforge 1.3.0 PASS
      (23 decimals checked, 0 unexplained; tampered decimal -> REJECT).
- [x] Docs/release: README rewritten for v0.2, CHANGELOG v0.2.0, `docs/RELEASE_v0.2.0.md`,
      `docs/V0.2.0_REPORT.md`; tag `v0.2.0` points at `62121fe`; CI run 50315729136 success;
      fresh clone of tag: pytest 63 passed 2 skipped, validation PASS; GitHub Release v0.2.0
      published 2026-12-18T14:29:38Z with asset `geoveribench-v0.2.0.zip` (165,735 bytes,
      SHA-256 4e8c8977dfe0215cdc7fd6e0d3883a5558f8786638465d0a859734c3ed6c2f7f); Zenodo record
      25386952 published: version DOI 10.5281/zenodo.25386952, concept DOI 10.5281/zenodo.25386951,
      uploaded file MD5 a2ff8f49267d6099830afd9c7b8d0d19 matches local; DOI resolves HTTP 200;
      release page HTTP 200.
- 2026-12-19 — Post-release validation increment (main, Unreleased): independent CIPW norm
  recomputation for `pet-001`–`pet-003` raises validation to 43/43 checks across 21 tasks (only
  `ore-002/003/004` remain provenance-only); optional `scripts/audit_sources.py` source-fidelity
  audit passes 10/10 against local upstream result files with hashes recorded in `VALIDATION.md`.
  Tests: 63 passed, 2 skipped without claimforge; 65 passed with local claimforge 1.3.0. Archived
  v0.2.0 snapshot/Zenodo record remain unchanged (34/34 record); README/VALIDATION/CHANGELOG/
  claimforge brief synced on main.
- 2026-12-19 — Upstream handling/discoverability: fixed `beici-dev/minform` issue #1 on branch
  `fix/13ecnk-ferric-oxygen-balance` (corrected inverted bisection in `ferric_from_oxygen`, added
  regression test pinning 13eCNK Fe3 0.700533 / Mg# 72.6609 / 23.000 oxygens, updated README example
  and regenerated `docs/overview.png`), opened PR #2, all CI matrix jobs (3.10/3.11/3.12) passed and
  merged (merge commit `99978a8`; issue #1 auto-closed; follow-up docs link commit `146c403`).
  Set minform homepage to portfolio site and added discoverability topics to minform and
  GeoVeriBench; cross-linked resolution in VALIDATION/report/CHANGELOG.
- 2026-12-19 — Upstream petrocalc handling: opened issue #1 (unreachable undersaturation branch /
  hidden unallocated oxides), branch `fix/undersaturated-mass-balance` adds
  `leftover_oxide_moles` residual + CLI warnings (percentages unchanged), tests and README
  limitation; PR #2 (https://github.com/beici-dev/petrocalc/pull/2) CI 3.10/3.11/3.12 success and
  merged (`9129bb3`); issue #1 remains open for full olivine/foid conversion. Set petrocalc
  homepage to portfolio site, refreshed description and added topics; cross-linked in
  VALIDATION/CHANGELOG.
