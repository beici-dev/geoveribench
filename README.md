# GeoVeriBench

**Verifiable AI for mineralogy, petrology, and ore deposits.**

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

## MCP server

The package ships a dependency-free stdio MCP server:

```bash
python -m geoveribench.mcp_server
```

Tools: `list_tasks`, `get_task`, `grade_answer`, `leaderboard`.
It exposes prompts and schemas, never reference answers in `get_task`, and returns deterministic
grades for submitted JSON responses.

## Repository layout

```text
tasks/                 public task prompts and answer schemas
answers/               frozen reference answers
src/geoveribench/      tasks, graders, runner, CLI, MCP server
tests/                 deterministic unit and MCP smoke tests
scripts/build_tasks.py task/answer generator and reference record
.github/workflows/     CI
```

## Upstream sources and citation

Reference numbers are derived from the author's open-source projects `minform` (Apache-2.0),
`petrocalc` (MIT), `spatial-cv-lab` (Apache-2.0), `bc-prospectivity` (MIT), and
`ore-aggregation` (MIT). See each task's `source` field and `NOTICE`.

Citation metadata is in `CITATION.cff`. Code and benchmark content are MIT licensed.
