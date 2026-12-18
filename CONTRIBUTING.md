# Contributing to GeoVeriBench

GeoVeriBench is a small public alpha. Contributions that make a task sharper, a reference more
defensible, or a failure mode more visible are welcome. The rules below exist so that every
number in the repository can be traced and rechecked.

## Ground rules

- Do not edit `tasks/`, `answers/`, or committed `results/` just to make an answer or report pass.
  A correction needs a derivation, a source, and a changelog entry.
- Do not commit credentials, tokens, private datasets, or model outputs you cannot share.
- Do not claim peer review, independent external validation, or benchmark adoption that has not
  happened. `VALIDATION.md` tracks that status explicitly.
- A new or changed reference must pass `python scripts/validate_references.py` and `pytest -q`.

## Adding a task

1. Pick a stable ID in the form `min-###`, `pet-###`, or `ore-###` (three-digit number, track
   prefix). IDs are never reused.
2. Write `tasks/<id>.json` with:
   - `id`, `track` (`mineralogy`, `petrology`, or `ore-deposits`), `title`, `difficulty`;
   - `prompt`: self-contained, unambiguous instructions, including units and any formula/
     convention the answer depends on;
   - `answer_format`: exact JSON keys and value types expected from a model;
   - `source`: `repo`, `file`, and `license` for the upstream value or derivation;
   - `tags`.
3. Write `answers/<id>.json` with numeric specs (`key`, `value`, `tol`, optional `weight`),
   concept aliases (`key`, `any_of`), labels (`key`, `value`), or booleans (`key`, `value`).
   The keys must exactly match `answer_format`.
4. Prefer deriving the reference from the numbers printed in the prompt where possible. If it
   is a report-specific constant, quote the source file and explain the derivation in the
   answer or a nearby comment in `scripts/build_tasks.py`.
5. Update `scripts/build_tasks.py` if the task is generated there so regeneration stays
   deterministic. Do not leave hand-edited task files that the generator would overwrite.
6. Run the gates:

   ```bash
   python -m pytest -q
   python scripts/validate_references.py
   ```

7. If the reference is directly computable from the prompt, add an independent check to
   `scripts/validate_references.py` that parses the prompt and recomputes it without importing
   `minform` or `petrocalc`. If it cannot be recomputed, say so in `VALIDATION.md` under the
   provenance-only coverage table instead of implying it was verified independently.

## Reporting a reference or prompt problem

Use the issue template `.github/ISSUE_TEMPLATE/validation_report.md`. Include the task ID,
your derived value or wording, the method or source you used, and whether you think the prompt
is ambiguous, the tolerance is wrong, or the reference is wrong. Corrections are recorded in
`CHANGELOG.md`; if a frozen value changes, the new version says which historical baseline is
superseded. See `VALIDATION.md` for the 30-minute external review protocol.

## Evaluating models

- Use `python -m geoveribench.cli run` with a new output file; do not overwrite historical
  raw runs.
- Report the protocol (repeats, timeout, retries, adapter, model IDs/variants/date), keep
  failed calls and parse failures in the denominator as zero scores, and label single runs as
  snapshots rather than stable rankings.
- Do not pass `debug=true` to `grade_answer` during interactive model evaluation; it exposes
  per-check expected values for debugging. Use the CLI runner and inspect committed checks
  afterwards.
- If you run the claimforge companion audit, set `CLAIMFORGE_CLI` to the executable; claimforge
  is a separate AGPL-3.0-or-later project and is not bundled here.
