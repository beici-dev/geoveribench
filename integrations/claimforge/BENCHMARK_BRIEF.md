# GeoVeriBench baseline brief

This brief summarizes the committed repeated-run baseline in
`results/leaderboard.json` (raw attempts in `results/run_20261218-222211.json`).
It is a three-repeat snapshot, not a stable model ranking. Failed calls and
parse failures remain in the denominator as zero scores.

| Model | Overall | 95% CI | Mineralogy | Petrology | Ore deposits | Attempts | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| `opencode-go/hy4-flash#high` | 0.694 | [0.520, 0.869] | 0.625 | 0.688 | 0.771 | 72 | 18 |
| `opencode-go/glm-5.3#high` | 0.684 | [0.526, 0.843] | 0.500 | 0.781 | 0.771 | 72 | 17 |
| `opencode-go/deepseek-v4.1-flash#high` | 0.674 | [0.494, 0.853] | 0.625 | 0.688 | 0.708 | 72 | 18 |

Each model completed 24 tasks with 3 repeats, 216 attempts in total. Mean latency
was 39.49 s for hy4-flash, 35.06 s for glm, and 39.50 s for deepseek-flash.
Final errors were 53 timeouts in total and no final HTTP errors; one HTTP
transport error was observed and recovered after one retry. The 95% intervals
overlap broadly, so the differences between models are not a ranking.

The independent validation harness (34 recomputed checks across 18 tasks,
24/24 reference answers perfect, 56 discrimination mutations with 0 failures)
and the provenance-only task list are recorded in `VALIDATION.md`. claimforge
verifies numeric provenance, not scientific truth.
