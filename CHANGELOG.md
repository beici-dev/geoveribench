# Changelog

## Unreleased

### Added

- `integrations/agent-skill/`: instructions-only OpenCode skill for the GeoVeriBench stdio
  MCP server, with an MCP config example and explicit rules against using `grade_answer` as an
  iterative oracle during model evaluation.
- `integrations/claimforge/`: optional read-only adapter flattening
  `results/leaderboard.json` into a claimforge manifest, allowlist for model-identifier tokens,
  and a verified baseline brief (`BENCHMARK_BRIEF.md`). Verified locally against claimforge
  1.3.0 (PASS, 17 decimals checked, 0 unexplained; tampered decimal -> REJECT). claimforge is
  not bundled and no claimforge MCP server exists in v1.3.0.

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
