# GeoVeriBench

**Verifiable AI for mineralogy, petrology, and ore deposits.**

[![CI](https://github.com/beici-dev/geoveribench/actions/workflows/ci.yml/badge.svg)](https://github.com/beici-dev/geoveribench/actions/workflows/ci.yml)
[![GitHub Pages](https://github.com/beici-dev/geoveribench/actions/workflows/pages.yml/badge.svg)](https://beici-dev.github.io/geoveribench/)
[![Release](https://img.shields.io/github/v/release/beici-dev/geoveribench?label=release&color=0F4D92)](https://github.com/beici-dev/geoveribench/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-4F7A4E.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-1F2937.svg)](pyproject.toml)
[![Tasks](https://img.shields.io/badge/tasks-24%20%C2%B7%203%20tracks-A26E12.svg)](tasks)
[![Validation harness](https://img.shields.io/badge/validation-43%20recomputed%20checks%20%C2%B7%20PASS-1F7A7A.svg)](VALIDATION.md)

**Live benchmark site:** <https://beici-dev.github.io/geoveribench/>  
**Repository:** <https://github.com/beici-dev/geoveribench> · **Release:** [v0.2.0](https://github.com/beici-dev/geoveribench/releases/tag/v0.2.0)  
**Archive DOI:** [10.5281/zenodo.25386952](https://doi.org/10.5281/zenodo.25386952) (v0.2.0; concept [10.5281/zenodo.25386951](https://doi.org/10.5281/zenodo.25386951))

> Deterministic, reference-checked geoscience micro-tasks for models and agents — no LLM judge,
> repeated runs with uncertainty, explicit error reporting, and errors kept in the denominator.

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
- References are audited: an independent reimplementation recomputes directly computable answers
  and an adversarial harness checks that every frozen check discriminates.

## Tracks (v0.2.0: 24 tasks, 3 tracks)

| Track | Tasks | What is checked |
|---|---:|---|
| Mineralogy | 8 | amphibole 23O vs 13eCNK basis divergence, water-bearing anion basis, olivine Fo molar ratio, plagioclase An content, pyroxene Wo-En-Fs, garnet Alm-Prp, ternary feldspar Or-Ab-An, fluorine on an anion site |
| Petrology | 8 | CIPW normative mineralogy of granite and basalt, silica undersaturation, TAS classification and Eu anomaly, A/CNK, molar Mg#, rare-earth chondrite normalisation, TAS fields across two volcanic compositions |
| Ore deposits | 8 | spatial-CV optimism on BC porphyry-Cu, residual-structure condition and TOST equivalence, I6 no-resuspension bound, I6 conditional lower bound under resuspension, cross-domain inflation arithmetic, block-size dependence, factorial slope/interaction, grid-dependent locatability |

### Task inventory

| ID | Track | Task | Upstream source |
|---|---|---|---|
| `min-001` | Mineralogy | Amphibole normalisation bases diverge | `minform` · Apache-2.0 |
| `min-002` | Mineralogy | Stoichiometric amphibole needs no ferric iron | `minform` · Apache-2.0 |
| `min-003` | Mineralogy | Olivine Fo content is molar, not weight | `minform` · Apache-2.0 |
| `min-004` | Mineralogy | Plagioclase An content from a mixed analysis | `minform` · Apache-2.0 |
| `min-005` | Mineralogy | Pyroxene Wo-En-Fs components from diopside | `minform` · Apache-2.0 |
| `min-006` | Mineralogy | Garnet Alm-Prp from a 60/40 solid solution | `minform` · Apache-2.0 |
| `min-007` | Mineralogy | Ternary feldspar Or-Ab-An recast | `minform` · Apache-2.0 |
| `min-008` | Mineralogy | Fluorine occupies an amphibole anion site | `minform` · Apache-2.0 |
| `pet-001` | Petrology | CIPW norm of Le Maitre average granite | `petrocalc` · MIT |
| `pet-002` | Petrology | CIPW norm of average basalt | `petrocalc` · MIT |
| `pet-003` | Petrology | Silica-undersaturated modified basalt | `petrocalc` · MIT |
| `pet-004` | Petrology | TAS classification and Eu anomaly | `petrocalc` · MIT |
| `pet-005` | Petrology | Aluminium saturation index of average granite | `petrocalc` · MIT |
| `pet-006` | Petrology | Molar Mg# of average basalt | `petrocalc` · MIT |
| `pet-007` | Petrology | Rare-earth chondrite normalisation | `petrocalc` · MIT |
| `pet-008` | Petrology | TAS classification across two volcanic fields | `petrocalc` · MIT |
| `ore-001` | Ore deposits | Spatial cross-validation inflation on BC porphyry-Cu | `bc-prospectivity` · MIT |
| `ore-002` | Ore deposits | Necessary condition for the spatial-CV gap | `spatial-cv-lab` · Apache-2.0 |
| `ore-003` | Ore deposits | I6 bound without resuspension | `ore-aggregation` · MIT |
| `ore-004` | Ore deposits | I6 becomes a conditional lower bound | `ore-aggregation` · MIT |
| `ore-005` | Ore deposits | Inflation across two unrelated spatial tasks | `bc-prospectivity` · MIT |
| `ore-006` | Ore deposits | Spatial-CV block-size dependence | `bc-prospectivity` · MIT |
| `ore-007` | Ore deposits | Structured residual: slope and block interaction | `spatial-cv-lab` · Apache-2.0 |
| `ore-008` | Ore deposits | Locatability depends on the spatial grid | `spatial-cv-lab` · Apache-2.0 |

Each task has a public JSON prompt/schema in `tasks/` and a frozen reference answer in `answers/`.
Grading supports numeric tolerance, concept aliases, label normalisation, and booleans. Overall
score is the weighted fraction of checks passed; parse failures score zero.

## Design principles

- **Deterministic references:** no LLM judge in the scoring loop.
- **Provenance:** each task names the upstream repository/file and license.
- **Independent checks:** `scripts/validate_references.py` (run in CI) recomputes 43 checks across
  21 tasks from prompt values without importing the upstream libraries (including an independent
  oxide-mole CIPW implementation for the three norm tasks), runs 56 discrimination mutations, and
  reports the three remaining provenance-only ore-deposit tasks explicitly. It found and corrected
  two v0.1 reference defects (see `VALIDATION.md`).
- **No credential leakage:** the core package has no runtime dependencies; the OpenCode model
  adapter shells out to a local CLI rather than reading tokens.
- **Honest scope:** 24 tasks are an initial public alpha, not a saturated leaderboard. Results are
  always reported per track with error counts and a task-level interval, and external human
  validation is tracked as open rather than claimed.

## Quick start

```bash
python -m pip install -e .
python -m pip install pytest
python -m pytest -q
python scripts/validate_references.py

# list tasks
python -m geoveribench.cli list

# smoke-test the grader with frozen reference answers
python -m geoveribench.cli run --reference --model reference/answer --out results

# evaluate a model through a local OpenCode server CLI (repeated-run protocol)
export OPENCODE_CLI=/path/to/opencode-cli
python -m geoveribench.cli run --model opencode-go/deepseek-v4.1-flash#high \
  --adapter opencode --timeout 90 --concurrency 6 --repeats 3 --retries 0 --out results

# or an OpenAI-compatible endpoint
python -m pip install "geoveribench[openai]"
export OPENAI_API_KEY=... OPENAI_BASE_URL=https://...
python -m geoveribench.cli run --model provider/model-name --adapter openai --out results
```

Evaluation outputs are written to `results/run_<timestamp>.json` and `results/leaderboard.json`.
No results are fabricated for the README; the public leaderboard is generated from real runs.
The full v0.2 protocol is documented in [`docs/PROTOCOL.md`](docs/PROTOCOL.md).

## Baseline v0.2 (real run, 2026-12-18)

Run file: [`results/run_20261218-222211.json`](results/run_20261218-222211.json); summary:
[`results/leaderboard.json`](results/leaderboard.json) and [`results/BASELINE.md`](results/BASELINE.md).
Conditions: local OpenCode Go `generate/text` adapter; 3 models × 24 tasks × 3 repeats = 216
attempts; per-call timeout 90 s; HTTP-transport retry limit 2 (1 retry call used; 1 HTTP transport
error observed and recovered); timeouts are not retried and remain in the denominator; concurrency
6; run duration 1,397.6 s (started 2026-12-18T13:58:54Z, finished 14:22:11Z).

| Model | Overall | 95% CI (task means) | Mineralogy | Petrology | Ore deposits | Attempts | Errors (timeout / HTTP / other) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `opencode-go/hy4-flash#high` | 0.694 | [0.520, 0.869] | 0.625 | 0.688 | 0.771 | 72 | 18 (18 / 0 / 0) | 39.49 |
| `opencode-go/glm-5.3#high` | 0.684 | [0.526, 0.843] | 0.500 | 0.781 | 0.771 | 72 | 17 (17 / 0 / 0) | 35.06 |
| `opencode-go/deepseek-v4.1-flash#high` | 0.674 | [0.494, 0.853] | 0.625 | 0.688 | 0.708 | 72 | 18 (18 / 0 / 0) | 39.50 |

Protocol: summary v0.2; repeats per task: 3; HTTP-transport retry limit: 2. Retry calls used: 1
(HTTP transport errors observed: 1, recovered after retry: 1). Failed calls and parse failures
remain in the denominator as zero scores. 95% CI is a normal approximation across per-task mean
scores, not a stable ranking.

**Read this carefully before comparing models.**

- These are repeated-run snapshot numbers on 24 tasks (3 repeats each), not a stable ranking.
  The 95% intervals overlap broadly: `hy4-flash#high` [0.520, 0.869], `glm-5.3#high`
  [0.526, 0.843], `deepseek-v4.1-flash#high` [0.494, 0.853]. Do not read the ordering as a
  result.
- Failed calls stay in the denominator as zero-score attempts. All 53 final errors were timeouts
  (18 hy4, 17 GLM, 18 DeepSeek); no final HTTP errors remained, and one HTTP transport error was
  observed and recovered by one retry. `glm-5.3#high` also had 2 non-error unparseable
  responses on `ore-003` (`parse_errors = 19`).
- `min-001`, `min-002`, and `min-008` timed out on all 9 attempts across the three models;
  `ore-003` failed all 9 attempts (1 timeout + 2 unparseable for GLM, 3 timeouts each for hy4 and
  DeepSeek); `pet-001` and `pet-002` were answered only by `glm-5.3#high` (0.750 and 0.667)
  while the other models timed out on all repeats. This is a harness/latency boundary, not a
  claim that the tasks are unsolvable.
- Partial-credit failures are kept in the record: for example `pet-008` scored 0.500 / 0.167 /
  0.500, `ore-004` 0.500 / 0.333 / 0.167, and `ore-002` 0.667 / 0.833 / 0.500 across hy4 / GLM /
  DeepSeek. See the raw JSON per-check `expected`/`got` fields.
- A pilot run with `--retries 0` under the same concurrency produced 32/216 HTTP 5xx transport
  errors and was excluded from the baseline; it is preserved under `results/pilots/` for
  transparency.
- The v0.1 raw run (`results/run_20261218-182433.json`, tag v0.1.0) is kept as history. v0.1 and
  v0.2 scores are not directly comparable on `min-001` and `min-004` because v0.2 corrects two
  reference defects found by independent validation (see `VALIDATION.md`).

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

## Validation and external review

- The independent validation harness is described in [`VALIDATION.md`](VALIDATION.md). Current
  local result: 24/24 reference answers score 1.0, 43/43 independent recomputations pass across
  21 tasks, 56/56 discrimination mutations reduce the score as intended, and structural errors
  are 0.
- Provenance-only tasks (report constants that cannot be recomputed from the prompt alone:
  `ore-002`, `ore-003`, `ore-004`) are listed explicitly rather than counted as independently
  recomputed. An optional source-fidelity audit (`scripts/audit_sources.py`, 10/10 checks on local
  upstream checkouts, hashes in `VALIDATION.md`) verifies those prompt/reference constants against
  the cited upstream result files; it is fidelity checking, not an independent re-run of the
  upstream models.
- External human validation is **open**, not claimed. The repository publishes a 30-minute
  review protocol and an issue template (`.github/ISSUE_TEMPLATE/validation_report.md`); reports
  are recorded as-is, and an empty response stays visibly empty. Public call:
  <https://github.com/beici-dev/geoveribench/issues/1> (open; no external reports received yet).

## Companion integrations

- **Agent skill:** [`integrations/agent-skill/`](integrations/agent-skill/README.md) is an
  instructions-only OpenCode skill for the GeoVeriBench stdio MCP server (`list_tasks`,
  `get_task`, `grade_answer`, `leaderboard`). It requires the agent to report returned scores
  verbatim, warns that `grade_answer` hides `expected` values by default while `debug=true`
  re-exposes them for local debugging (never as an evaluation oracle), and repeats the
  single-run snapshot caveats. The README includes an OpenCode MCP config example.
- **claimforge numeric-provenance audit:** [`integrations/claimforge/`](integrations/claimforge/README.md)
  provides an optional adapter that flattens `results/leaderboard.json` into a claimforge
  manifest and checks [`BENCHMARK_BRIEF.md`](integrations/claimforge/BENCHMARK_BRIEF.md).
  Locally verified against claimforge 1.3.0: **PASS** with 23 decimals checked and 0 unexplained across a 64-slot manifest; a tampered decimal copy returns **REJECT**. claimforge is a separate AGPL-3.0-or-later project (CLI + OpenCode plugin,
  no MCP server in 1.3.0); it proves numeric provenance, not truth, is not bundled, and is not
  required to use GeoVeriBench.

## Repository layout

```text
tasks/                 public task prompts and answer schemas
answers/               frozen reference answers
src/geoveribench/      tasks, graders, runner, CLI, MCP server
tests/                 deterministic unit, MCP smoke, validation, integration tests
scripts/               task generator, reference validation, source audit, result renderer, site-data builder
results/               committed v0.2 baseline run, leaderboard, BASELINE.md; historical v0.1 raw run
site/                  static editorial benchmark site (GitHub Pages)
integrations/          optional agent skill and claimforge manifest adapter
docs/                  protocol, sprint report, release notes
VALIDATION.md          independent validation and external-review protocol
CONTRIBUTING.md        task and correction rules
.github/workflows/     CI and Pages
```

## Upstream sources and citation

Reference values are derived from the author's open-source projects `minform` (Apache-2.0),
`petrocalc` (MIT), `spatial-cv-lab` (Apache-2.0), `bc-prospectivity` (MIT), and
`ore-aggregation` (MIT). See each task's `source` field and `NOTICE`.

Citation metadata is in `CITATION.cff`; archived releases are on Zenodo at
[10.5281/zenodo.25386952](https://doi.org/10.5281/zenodo.25386952).
Code and benchmark content are MIT licensed. This is an alpha research benchmark and is not
peer reviewed.
