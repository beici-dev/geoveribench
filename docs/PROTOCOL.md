# Evaluation protocol

This document defines what a GeoVeriBench baseline number means. The current public protocol is
**v0.2** (release 0.2.0). The v0.1 snapshot is kept in `results/run_20261218-182433.json` and in
the v0.1.0 release history as a historical record.

## Tasks and scoring

- A task is a closed JSON-answer prompt with an `answer_format` schema and a frozen reference in
  `answers/`. Prompts are sent with a single system instruction requesting exactly one JSON object
  with the requested keys and types. No tools, retrieval, or follow-up turns are provided to the
  model in this protocol.
- Each check has a type and a weight (default 1):
  - `numeric`: pass if `|got - expected| <= tol` (or `tol * |expected|` when `"relative": true`);
    non-finite or non-numeric values fail.
  - `concept`: case-insensitive substring match against any listed alias.
  - `label`: case/space/hyphen/underscore-insensitive exact match.
  - `boolean`: JSON boolean, or the strings `true`/`yes`/`1` and `false`/`no`/`0`.
- Task score = (weight of passed checks) / (total weight of checks). Empty responses, non-JSON
  responses, missing keys, and failed calls score **0** for the task/attempt. There is no LLM judge
  and no manual override in the scoring loop.
- Model summary: `overall` is the mean task-attempt score across all attempts; each `tracks` value
  is the mean score of attempts in that track. With balanced repeats these are also the means of
  per-task means.

## Repeated runs, errors, and retries (v0.2)

The committed v0.2 baseline uses:

| setting | value |
|---|---|
| tasks | 24 (3 tracks × 8) |
| models | 3 (see `results/leaderboard.json` for exact IDs and variants) |
| repeats per (model, task) | 3 independent calls |
| per-call timeout | 90 s |
| retries | 2 for **HTTP transport errors only** (`5xx`/HTTP failures); timeouts are not retried and score 0 in the denominator |
| concurrency | 6 |
| adapter | local OpenCode Go `generate/text` CLI adapter |
| sampling controls | none exposed by the remote API; repeats measure run-to-run variability, not fixed seeds |

Each raw attempt record stores the model/provider/variant, task, repeat index, score, passed/total
checks, parse error, final error, error kind (`timeout`, `http`, `other`), list of attempt errors,
retry count, latency, response text, and per-check `got`/`expected` values for audit. References
are loaded once at run start and frozen for the duration of the run.

The CLI supports `--repeats N` and `--retries R`. `--retries` applies only to errors classified as
`http` (transport/gateway failures such as HTTP 502); timeouts are never retried. The payload
records `retry_policy`, every attempt error, retry counts, and the summary reports
`transport_errors_observed` and `recovered_after_retry` alongside final `errors`, `timeouts`, and
`http_errors`, so transport recovery is visible and not confused with model success. A
no-retry run is a different protocol and must be reported separately. A high-concurrency pilot
with `--retries 0` (32/216 HTTP 5xx errors, scores depressed) is preserved under `results/pilots/`
and is **not** used as the v0.2 baseline; the baseline uses up to 2 HTTP transport retries.

## Statistics and uncertainty

- For each model, `overall_ci95` is a **normal-approximation 95% interval across per-task mean
  scores**: `overall ± 1.96 × sd(task_means) / sqrt(n_tasks)`, clipped to `[0, 1]`. It is not a
  bootstrap interval, not a confidence interval over attempts, and not a significance test between
  models.
- Per-task mean, standard deviation (sample, n−1), min, max, attempt count, and error count are
  stored in `task_stats` inside `results/leaderboard.json`.
- With 24 tasks and 3 repeats the interval is wide and sensitive to task sampling. A difference
  between two models on one snapshot is **not** evidence of a stable ranking; no model is declared
  best. Reporting a future repeated-run study should add uncertainty over tasks and attempts
  explicitly before making comparative claims.
- The summary also reports `errors`, `timeouts`, `http_errors`, `other_errors`, `parse_errors`,
  `error_rate`, `retries_used`, `transport_errors_observed`, and `recovered_after_retry`
  separately. Parse failures include empty responses from failed calls under the current grader
  interface, so `parse_errors >= errors` can occur. Failed calls from all attempts are zero-score
  attempts; transport errors observed and recovered are also reported.

## What the baseline measures and does not measure

Measured: one-shot, closed-book, JSON-formatted geoscience micro-task performance through a
specific adapter, date, model variant, and timeout on the 24 public tasks.

Not measured: tool use, multi-turn reasoning, retrieval, calibration, cost-normalised performance,
robustness to paraphrase, or human expert agreement. The 24-task set is an alpha sample. Reference
derivations and independent validation coverage are documented in `VALIDATION.md`.

## Reproduce

```bash
python -m pip install -e .
python -m pytest -q
python scripts/validate_references.py
python -m geoveribench.cli run \
  --model opencode-go/glm-5.3#high \
  --model opencode-go/deepseek-v4.1-flash#high \
  --model opencode-go/hy4-flash#high \
  --adapter opencode --timeout 90 --concurrency 6 \
  --repeats 3 --retries 2 --out results
python scripts/render_results.py
python scripts/build_site_data.py
```

The model IDs/variants and environment are recorded in the raw run's `results` and `protocol`
blocks. Re-running after the snapshot date can produce different outputs because remote model
versions or serving conditions may change; that is why every raw response is committed and every
summary is regenerated from it rather than edited by hand.
