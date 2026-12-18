# Changelog

## Unreleased

### Changed

- Independent validation harness now also recomputes the three CIPW petrology tasks
  (`pet-001`–`pet-003`) with a separate oxide-mole norm implementation: **43/43 checks across 21
  tasks** pass (24/24 reference answers perfect, 56 discrimination mutations 0 failures). Only
  `ore-002`, `ore-003`, `ore-004` remain provenance-only (report constants), listed explicitly in
  `VALIDATION.md`. README badge/summary and claimforge brief updated; the archived v0.2.0 snapshot
  keeps its 34/34 record.
- Added optional `scripts/audit_sources.py` source-fidelity audit: locally **10/10 checks** pass
  against cited upstream result files (`spatial-cv-lab/out/paper_stats.json`,
  `california.json`, `ore-aggregation/.../round4_summary.json`, `round4_no_resuspension_H.csv`)
  with SHA-256 hashes recorded in `VALIDATION.md`. This verifies cited constants, not an
  independent re-run of the upstream models.
- Upstream fix merged for the `min-001` residual defect: `beici-dev/minform` PR #2
  (<https://github.com/beici-dev/minform/pull/2>, merge commit `99978a8`) corrects the 13eCNK
  oxygen-balance bisection, adds the regression test, and updates the README/figure; issue #1
  closed. Archived minform Zenodo v0.1.2 predates the fix.
- Upstream `petrocalc` PR #2 (<https://github.com/beici-dev/petrocalc/pull/2>, merge commit
  `9129bb3`) adds `leftover_oxide_moles` reporting and CLI warnings for compositions the simplified
  CIPW norm does not fully allocate (percentages unchanged); full undersaturation conversion remains
  open in <https://github.com/beici-dev/petrocalc/issues/1>.

## v0.2.0 — 2026-12-18

**DOI:** [10.5281/zenodo.25386952](https://doi.org/10.5281/zenodo.25386952) (v0.2.0; concept [10.5281/zenodo.25386951](https://doi.org/10.5281/zenodo.25386951))  
**Live site:** <https://beici-dev.github.io/geoveribench/>  
**External validation call:** <https://github.com/beici-dev/geoveribench/issues/1> (open)

### Added

- **12 new tasks (24 total; 3 tracks × 8):** `min-005`–`min-008` (pyroxene Wo-En-Fs, garnet
  Alm-Prp, ternary feldspar Or-Ab-An, fluorine on an amphibole anion site), `pet-005`–`pet-008`
  (A/CNK, molar Mg#, chondrite REE normalisation, IUGS TAS fields), `ore-005`–`ore-008`
  (cross-domain inflation arithmetic, block-size dependence, factorial slope/interaction,
  grid-dependent locatability). All carry source repo/file/license provenance.
- **Repeated-run protocol v0.2:** `--repeats`, HTTP-transport-only `--retries` (default 0,
  recorded separately from timeouts), per-attempt error taxonomy (`timeout`/`http`/`other`),
  `attempt_errors`, `retry_count`, `transport_errors_observed`, `recovered_after_retry`,
  per-task `task_stats`, and a normal-approximation `overall_ci95` across per-task means.
  References are frozen for the duration of a run.
- **MCP expected-value hiding:** `grade_answer` hides per-check `expected` values by default;
  `debug=true` (or CLI `grade --debug`) re-exposes them for local debugging only.
- **Independent validation harness** (`scripts/validate_references.py`, `VALIDATION.md`, CI):
  34/34 recomputed checks across 18 tasks without importing `minform`/`petrocalc`, 56/56
  discrimination mutations, 24/24 perfect reference answers, 0 structural errors. It found and
  corrected two v0.1 reference defects: `min-004` An `50.0` → `48.508792` mol%, and `min-001`
  13eCNK Fe3/Mg# `0.878055/76.0349` → `0.700533/72.6609` (reported upstream as
  `beici-dev/minform#1`; 23O values unchanged).
- **Companion integrations:** instructions-only OpenCode agent skill
  (`integrations/agent-skill/`) and claimforge manifest adapter/brief
  (`integrations/claimforge/`). v0.2 manifest has 64 slots; brief audit PASS with 23 decimals
  checked and 0 unexplained; tampered decimal → REJECT. claimforge is not bundled and has no
  MCP server in v1.3.0.
- **Docs/process:** `docs/PROTOCOL.md`, `CONTRIBUTING.md`, GitHub issue template for
  independent validation reports, `docs/V0.2.0_REPORT.md`.
- **Baseline v0.2.0:** 3 models × 24 tasks × 3 repeats = 216 attempts through the local OpenCode
  Go adapter (per-call timeout 90 s, HTTP transport retry limit 2, one retry used and recovered;
  timeouts not retried and kept in the denominator; run `results/run_20261218-222211.json`).

| Model | Overall | 95% CI (task means) | Mineralogy | Petrology | Ore deposits | Attempts | Errors (timeout / HTTP / other) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `opencode-go/hy4-flash#high` | 0.694 | [0.520, 0.869] | 0.625 | 0.688 | 0.771 | 72 | 18 (18 / 0 / 0) | 39.49 |
| `opencode-go/glm-5.3#high` | 0.684 | [0.526, 0.843] | 0.500 | 0.781 | 0.771 | 72 | 17 (17 / 0 / 0) | 35.06 |
| `opencode-go/deepseek-v4.1-flash#high` | 0.674 | [0.494, 0.853] | 0.625 | 0.688 | 0.708 | 72 | 18 (18 / 0 / 0) | 39.50 |

  Intervals overlap broadly and this is a single three-repeat snapshot, not a stable ranking.
- **Site v0.2:** renders 24 tasks, 3 models, 95% intervals, attempts, and separate error counts.

### Changed

- Version bumped to `0.2.0`; README, task inventory, baseline table, protocol, site and claimforge
  brief regenerated from committed results.
- `results/pilots/` preserves the first high-concurrency pilot (HTTP 5xx transport errors,
  `--retries 0`) as a non-baseline pilot; the v0.2 baseline uses up to 2 HTTP transport retries.
- v0.1 raw baseline (`results/run_20261218-182433.json`, tag `v0.1.0`) is preserved as history;
  the two reference corrections above mean v0.1 and v0.2 scores are not directly comparable on
  `min-001` and `min-004`.

## v0.1.0 — 2026-12-18

Initial public alpha release of GeoVeriBench.

### Added

- **12 deterministic tasks in 3 tracks** — Mineralogy (4), Petrology (4), Ore deposits (4) — with
  public JSON prompts/schemas in `tasks/` and frozen reference answers in `answers/`.
- **Deterministic grading** for numeric tolerance, concept aliases, label normalisation, and
  booleans; no LLM judge in the scoring loop. Overall score is the weighted fraction of checks
  passed; parse failures and failed calls score zero.
- **MCP stdio server** (`python -m geoveribench.mcp_server`) with `list_tasks`, `get_task`,
  `grade_answer`, and `leaderboard`; `get_task` never returns reference answers.
- **CLI and adapters** for a local OpenCode Go server CLI and any OpenAI-compatible endpoint, with
  per-call timeout and concurrency controls.
- **Editorial benchmark site** in `site/`, deployed with GitHub Pages at
  <https://beici-dev.github.io/geoveribench/>; the page renders only committed real results from
  `site/data.json`.
- **First real baseline snapshot**: 2 models × 12 tasks = 24 attempts, raw responses and per-check
  details committed in `results/run_20261218-182433.json`, summary in `results/leaderboard.json`
  and `results/BASELINE.md`.
- **Tests and CI**: 29 pytest tests covering graders, task loading, reference-answer smoke run,
  and MCP tools; GitHub Actions CI and Pages workflows.

### Baseline snapshot (single run, not a ranking)

| Model | Overall | Mineralogy | Petrology | Ore deposits | Errors (timeout / HTTP) |
|---|---:|---:|---:|---:|---:|
| `opencode-go/glm-5.3#high` | 0.618 | 0.500 | 0.854 | 0.500 | 4 (2 / 2) |
| `opencode-go/deepseek-v4.1-flash#high` | 0.417 | 0.250 | 0.500 | 0.500 | 4 (4 / 0) |

All errors are retained in the denominator as zero-score attempts. `glm-5.3#high` had two 180 s
timeouts (`min-001`, `min-002`) and two transient local-server HTTP 404s (`ore-002`, `ore-003`);
`deepseek-v4.1-flash#high` had four 180 s timeouts (`min-001`, `min-002`, `pet-001`, `pet-002`).

### Known limitations

- 12 tasks is an initial public alpha, not a saturated leaderboard or a stable model ranking.
- The committed baseline is a single run per model with no retries and no confidence intervals.
- Transient harness/server HTTP errors are recorded rather than silently retried; a future
  protocol will separate retry policy from model scoring.
- Reference values for mineralogy and petrology tasks derive from the author's open-source
  `minform` and `petrocalc` projects; ore-deposit tasks derive from `spatial-cv-lab`,
  `bc-prospectivity`, and `ore-aggregation` as listed per task.
