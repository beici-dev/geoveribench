# GeoVeriBench initial alpha baseline brief

This brief summarizes the committed single-run baseline in
`results/leaderboard.json` (raw attempts in `results/run_20261218-182433.json`).
It is a snapshot, not a stable model ranking. Failed attempts are kept in the
denominator as zero-score attempts.

| Model | Overall | Mineralogy | Petrology | Ore deposits |
|---|---:|---:|---:|---:|
| `opencode-go/glm-5.3#high` | 0.618 | 0.500 | 0.854 | 0.500 |
| `opencode-go/deepseek-v4.1-flash#high` | 0.417 | 0.250 | 0.500 | 0.500 |

Mean latency was 54.50 s for `opencode-go/glm-5.3#high` and 92.48 s for
`opencode-go/deepseek-v4.1-flash#high`.

Each model completed all 12 tasks with 4 failed attempts. `opencode-go/glm-5.3#high`
recorded two 180 s timeouts and two transient local-server HTTP 404 errors;
`opencode-go/deepseek-v4.1-flash#high` recorded four 180 s timeouts. The two
HTTP 404 responses are harness/server errors, not model refusals, and are still
scored zero in this committed snapshot rather than silently retried.

The ore-deposits track score is 0.500 for both models. This brief is checked by
claimforge against a manifest generated from `results/leaderboard.json`;
claimforge verifies numeric provenance, not scientific truth.
