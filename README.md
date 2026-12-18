# GeoVeriBench

**Verifiable AI for mineralogy, petrology, and ore deposits.**

[![CI](https://github.com/beici-dev/geoveribench/actions/workflows/ci.yml/badge.svg)](https://github.com/beici-dev/geoveribench/actions/workflows/ci.yml)
[![GitHub Pages](https://github.com/beici-dev/geoveribench/actions/workflows/pages.yml/badge.svg)](https://beici-dev.github.io/geoveribench/)
[![Release](https://img.shields.io/github/v/release/beici-dev/geoveribench?label=release&color=0F4D92)](https://github.com/beici-dev/geoveribench/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-4F7A4E.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-1F2937.svg)](pyproject.toml)
[![Tasks](https://img.shields.io/badge/tasks-12%20%C2%B7%203%20tracks-A26E12.svg)](tasks)

**Live benchmark site:** <https://beici-dev.github.io/geoveribench/>  
**Repository:** <https://github.com/beici-dev/geoveribench> · **Release:** [v0.1.0](https://github.com/beici-dev/geoveribench/releases/tag/v0.1.0)

> Deterministic, reference-checked geoscience micro-tasks for models and agents — no LLM judge,
> no hidden retries in the baseline, and errors kept in the denominator.

Large language models are increasingly used to draft geochemical calculations, classify rocks,
read mineral formula conventions, and summarize ore-deposit evidence. In this domain a wrong
number is not a style issue: it can invalidate a whole interpretation. GeoVeriBench asks a narrow,
checkable question: **can a model or agent solve real geoscience micro-tasks whose answers are
verified deterministically against frozen references?**

## Why this exists

- General-purpose benchmarks rarely test mineral-normalisation conventions, CIPW mass balance,
  spatial cross-validation leakage, or colloidal-transport bounds.
- Deterministic checks make results reproducible without a paid grader or LLM-as-judge noise.
- The same task collection doubles as tooling: an MCP server exposes task lookup and grading to any
  compatible agent client.

## Tracks (v0.1.0: 12 tasks, 3 tracks)

| Track | Tasks | What is checked |
|---|---:|---|
| Mineralogy | 4 | amphibole 23O vs 13eCNK basis divergence, water-bearing anion basis, olivine Fo molar ratio, plagioclase An content |
| Petrology | 4 | CIPW normative mineralogy of granite and basalt, silica undersaturation, TAS classification and Eu anomaly |
| Ore deposits | 4 | spatial-CV optimism on BC porphyry-Cu, residual-structure condition and TOST equivalence, I6 no-resuspension bound, I6 conditional lower bound under resuspension |

### Task inventory

| ID | Track | Task | Upstream source |
|---|---|---|---|
| `min-001` | Mineralogy | Amphibole normalisation bases diverge | `minform` · Apache-2.0 |
| `min-002` | Mineralogy | Stoichiometric amphibole needs no ferric iron | `minform` · Apache-2.0 |
| `min-003` | Mineralogy | Olivine Fo content is molar, not weight | `minform` · Apache-2.0 |
| `min-004` | Mineralogy | Plagioclase An content from a mixed analysis | `minform` · Apache-2.0 |
| `pet-001` | Petrology | CIPW norm of Le Maitre average granite | `petrocalc` · MIT |
| `pet-002` | Petrology | CIPW norm of average basalt | `petrocalc` · MIT |
| `pet-003` | Petrology | Silica-undersaturated modified basalt | `petrocalc` · MIT |
| `pet-004` | Petrology | TAS classification and Eu anomaly | `petrocalc` · MIT |
| `ore-001` | Ore deposits | Spatial cross-validation inflation on BC porphyry-Cu | `bc-prospectivity` · MIT |
| `ore-002` | Ore deposits | Necessary condition for the spatial-CV gap | `spatial-cv-lab` · Apache-2.0 |
| `ore-003` | Ore deposits | I6 bound without resuspension | `ore-aggregation` · MIT |
| `ore-004` | Ore deposits | I6 becomes a conditional lower bound | `ore-aggregation` · MIT |

Each task has a public JSON prompt/schema in `tasks/` and a frozen reference answer in `answers/`.
Grading supports numeric tolerance, concept aliases, label normalisation, and booleans. Overall
score is the weighted fraction of checks passed; parse failures score zero.

## Design principles

- **Deterministic references:** no LLM judge in the scoring loop.
- **Provenance:** each task names the upstream repository/file and license.
- **No credential leakage:** the core package has no runtime dependencies; the OpenCode model
  adapter shells out to a local CLI rather than reading tokens.
- **Honest scope:** 12 tasks are an initial public alpha, not a saturated leaderboard. The benchmark
  grows with external scrutiny; results are always reported per track and with parse-error counts.

## Quick start

```bash
python -m pip install -e .
python -m pip install pytest
python -m pytest -q

# list tasks
python -m geoveribench.cli list

# smoke-test the grader with frozen reference answers
python -m geoveribench.cli run --reference --model reference/answer --out results

# evaluate a model through a local OpenCode server CLI
export OPENCODE_CLI=/path/to/opencode-cli
python -m geoveribench.cli run --model opencode-go/deepseek-v4.1-flash#high --adapter opencode --out results

# or an OpenAI-compatible endpoint
python -m pip install "geoveribench[openai]"
export OPENAI_API_KEY=... OPENAI_BASE_URL=https://...
python -m geoveribench.cli run --model provider/model-name --adapter openai --out results
```

Evaluation outputs are written to `results/run_<timestamp>.json` and `results/leaderboard.json`.
No results are fabricated for the README; the public leaderboard is generated from real runs.

## Baseline v0.1 (real run, 2026-12-18)

First public baseline: 2 models × 12 tasks = 24 attempts through the local OpenCode Go
`generate/text` adapter (per-call timeout 180 s, no retries for failed calls; raw response and
grader checks for every attempt are in [`results/run_20261218-182433.json`](results/run_20261218-182433.json)).
`results/BASELINE.md` and `site/data.json` are generated from `results/leaderboard.json`.

| Model | Overall | Mineralogy | Petrology | Ore deposits | Tasks | Errors (timeout / HTTP) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `opencode-go/glm-5.3#high` | 0.618 | 0.500 | 0.854 | 0.500 | 12 | 4 (2 / 2) | 54.50 |
| `opencode-go/deepseek-v4.1-flash#high` | 0.417 | 0.250 | 0.500 | 0.500 | 12 | 4 (4 / 0) | 92.48 |

**Read this carefully before comparing models.**

- These are single-run snapshot numbers on 12 tasks, not a stable ranking. Small task counts and
  high per-task variance dominate differences between two models.
- Errors are kept in the denominator as zero-score attempts and are not hidden. Each run has 4
  failed attempts with an empty response: `deepseek-v4.1-flash#high` hit four 180 s timeout
  ceilings (`min-001`, `min-002`, `pet-001`, `pet-002`); `glm-5.3#high` hit two 180 s timeouts
  (`min-001`, `min-002`) and two transient HTTP 404 errors from the local server (`ore-002`,
  `ore-003`) — the 404s are harness/server errors, not model refusals, and are still scored zero
  in this committed snapshot rather than silently retried.
- Several non-timeout answers fail on specific checks (for example `pet-001` and `pet-002` for
  GLM-5.3; `min-004`, `ore-002`, `ore-003`, `ore-004` for DeepSeek Flash). See the raw JSON for
  per-check expected/got values.
- The timeout ceiling is an explicit part of this harness snapshot: slow high-effort reasoning on
  small arithmetic tasks is recorded as a timeout, not silently retried. A future protocol will
  report repeated runs and confidence intervals.

## MCP server

The package ships a dependency-free stdio MCP server:

```bash
python -m geoveribench.mcp_server
```

Tools: `list_tasks`, `get_task`, `grade_answer`, `leaderboard`.
It exposes prompts and schemas, never reference answers in `get_task`, and returns deterministic
grades for submitted JSON responses. `grade_answer` hides per-check expected values by default;
passing `debug=true` re-exposes them for local debugging only and must not be used as an iterative
oracle during model evaluation.

## Companion integrations

- **Agent skill:** [`integrations/agent-skill/`](integrations/agent-skill/README.md) is an
  instructions-only OpenCode skill for the GeoVeriBench stdio MCP server (`list_tasks`,
  `get_task`, `grade_answer`, `leaderboard`). It requires the agent to report returned scores
  verbatim, warns that `grade_answer` exposes per-check `expected` values for debugging and must
  not be used as an iterative oracle during model evaluation, and repeats the single-run
  snapshot caveats. The README includes an OpenCode MCP config example.
- **claimforge numeric-provenance audit:** [`integrations/claimforge/`](integrations/claimforge/README.md)
  provides an optional adapter that flattens `results/leaderboard.json` into a claimforge
  manifest and checks [`BENCHMARK_BRIEF.md`](integrations/claimforge/BENCHMARK_BRIEF.md). Locally
  verified against claimforge 1.3.0: **PASS** with 17 decimals checked and 0 unexplained; a
  tampered `0.619` copy returns **REJECT**. claimforge is a separate AGPL-3.0-or-later project
  (CLI + OpenCode plugin, no MCP server in 1.3.0); it proves numeric provenance, not truth, is
  not bundled, and is not required to use GeoVeriBench.

## Repository layout

```text
tasks/                 public task prompts and answer schemas
answers/               frozen reference answers
src/geoveribench/      tasks, graders, runner, CLI, MCP server
tests/                 deterministic unit, MCP smoke, and integration tests
scripts/               task generator, result renderer, site-data builder
results/               committed baseline run, leaderboard, BASELINE.md
site/                  static editorial benchmark site (GitHub Pages)
integrations/          optional agent skill and claimforge manifest adapter
.github/workflows/     CI and Pages
```

## Upstream sources and citation

Reference numbers are derived from the author's open-source projects `minform` (Apache-2.0),
`petrocalc` (MIT), `spatial-cv-lab` (Apache-2.0), `bc-prospectivity` (MIT), and
`ore-aggregation` (MIT). See each task's `source` field and `NOTICE`.

Citation metadata is in `CITATION.cff`. Code and benchmark content are MIT licensed.
