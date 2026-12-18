---
name: geoveribench
description: "Check geoscience micro-answers deterministically with GeoVeriBench (mineralogy, petrology, ore deposits) and keep benchmark numbers traceable. Use when asked to grade geoscience calculations or JSON answers, inspect GeoVeriBench tasks or baseline results, or draft a benchmark report that must not hand-type decimals."
---

# GeoVeriBench verifiable geoscience checks

GeoVeriBench provides deterministic tasks and graders for mineralogy, petrology, and
ore-deposit evidence, exposed through a dependency-free stdio MCP server. There is no LLM
judge in the scoring loop. The MCP tools are read-only with respect to tasks and answers:

| tool | use |
|---|---|
| `list_tasks` | list task IDs, track, difficulty, title, tags |
| `get_task` | fetch the public prompt and answer schema for one task ID (reference answers are not exposed) |
| `grade_answer` | grade one JSON response string against the frozen reference; expected values are hidden unless `debug=true` |
| `leaderboard` | read the committed local `results/leaderboard.json` summary when available |

## Workflow: answer and check a task

1. Call `list_tasks` and pick a task ID from the relevant track. Call `get_task` and read its
   `prompt`, `answer_format`, and `source`.
2. Compute the answer yourself or with your available tools. Return one JSON object whose
   keys and value types match `answer_format` exactly.
3. Call `grade_answer` **once** with that final JSON string (without `debug`). Report the
   returned `score`, `passed`, `total`, and `parse_error` verbatim; never round up, invent a
   score, or call a failed attempt a pass.
4. If the user is evaluating a model, **do not** use `grade_answer` as an iterative oracle.
   The default response hides `expected` values, but `debug=true` returns per-check `expected`
   and `got` fields for local debugging; using repeated calls with debug to extract expected
   values would leak the frozen reference. Use the `geoveribench.cli run` command for actual
   evaluation runs and inspect the committed `results/run_*.json` afterwards.

## Workflow: report the baseline honestly

- Take benchmark decimals only from the committed `results/leaderboard.json` (or
  `results/run_*.json`), not from memory or previous drafts.
- Always state that the initial 12-task baseline is a single-run snapshot and not a stable
  ranking, and that timeouts and failed calls remain in the denominator as zero-score
  attempts.
- Distinguish model errors from harness/server errors (for example transient local HTTP 404
  responses), and never silently retry or drop failed attempts when quoting a committed run.
- For provenance-checked prose, use the companion integration in `integrations/claimforge/`:
  generate a claimforge manifest with `leaderboard_manifest.py`, then run
  `claimforge audit <brief.md> -m <manifest.json> --allowlist integrations/claimforge/allowlist.txt`.
  claimforge verifies that decimals exist in the manifest; it proves provenance, not truth,
  and it is not a substitute for deterministic GeoVeriBench grading.

## Boundaries

- Do not edit `tasks/`, `answers/`, or committed `results/` to make an answer or report pass.
- Do not claim that a tool, publication, or score exists unless a command returned it.
- The GeoVeriBench package has no runtime dependencies; model calls need the user's own
  configured adapter or API access.
