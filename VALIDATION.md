# Validation of GeoVeriBench references

GeoVeriBench makes a narrow claim: a response is scored deterministically against a frozen
reference. That claim is only as strong as the references and the graders. This document records
what has been checked, how, and what has **not** been externally validated yet.

No claim of external peer review or independent external replication is made here. The checks
below are an independent reimplementation and adversarial harness run inside this repository;
they reduce derivation risk and make external review cheap, but they do not substitute for a
human reviewer who was not involved in building the tasks.

## What is checked automatically

`python scripts/validate_references.py` (also run in CI) performs three layers:

1. **Structural checks** — task/answer counts match; every answer key matches its public
   `answer_format`; no duplicate keys; finite numeric values; non-negative tolerances; non-empty
   concept aliases and labels; every task has source repo/file/license provenance.
2. **Independent recomputation** — a local implementation using standard molar masses (without
   importing `minform` or `petrocalc`) re-derives every directly computable reference from the
   numbers printed in the task prompt and the definition stated in the prompt. The harness also
   checks one qualitative identity (`min-008`: F occupying an anion site lowers Si apfu on a
   fixed anion basis) and two IUGS TAS field lookups (`pet-008`).
3. **Discrimination tests** — every frozen reference answer must score 1.0; perturbing each
   individual numeric/alias/label/boolean check beyond tolerance must reduce the score; deleting
   any key must reduce the score; empty and non-JSON responses must score 0.0.

### Latest local result (2026-12-18, v0.2 working tree)

- Tasks: **24** (3 tracks × 8 tasks)
- Independent recomputation: **34/34 checks passed across 18 tasks**
- Reference answers perfect: **24/24**
- Discrimination mutations: **56 tested, 0 failures**; empty/garbage responses scored 0 for all
  tasks; missing-key probes failed as expected
- Structural errors: **0**
- Verdict: **PASS**

### Coverage

| Task group | Independent recomputation from prompt | Provenance-only (source-based) |
|---|---|---|
| Mineralogy | `min-001`, `min-002`, `min-003`, `min-004`, `min-005`, `min-006`, `min-007`, `min-008` | — |
| Petrology | `pet-004` (Eu anomaly), `pet-005`, `pet-006`, `pet-007`, `pet-008` (TAS fields) | `pet-001`, `pet-002`, `pet-003` |
| Ore deposits | `ore-001`, `ore-005`, `ore-006`, `ore-007`, `ore-008` | `ore-002`, `ore-003`, `ore-004` |

**Provenance-only tasks** are checks whose answers are report-specific constants or conceptual
statements from the cited upstream project (CIPW norms, the I6 model outputs, TOST p-value). They
are not recomputed from the prompt here; their risk is reference derivation error in the upstream
project. Their source repository and file are named on every task, and the task/answer pair is
still subject to structural and discrimination tests. This boundary is stated rather than blurred.

### Reference corrections found by this harness

Independent recomputation caught two real defects in the v0.1 references:

1. **`min-004` (plagioclase An):** the frozen `an_mol_percent` was `50.0 ± 2.0`, carried over from
   a rounded test expectation. The prompt's 50/50 wt% albite-anorthite mixture actually gives
   **48.5088 mol% An** (molar `Ca/(Ca+Na)`), and both `minform.feldspar` and the independent
   script give 48.509. In v0.2 the reference is corrected to `48.508792` with tolerance `1.0`.
2. **`min-001` (13eCNK amphibole):** the v0.1 `fe3_13eCNK = 0.878055` and `mg_13eCNK = 76.0349`
   came from the upstream `minform.ferric_from_oxygen` helper, whose bisection compares the
   computed oxygen total in the wrong direction (it searches x ≥ 0.5 after the first midpoint and
   stops at the best sampled boundary x=0.5 instead of the root x≈0.3989). Solving the oxygen
   balance algebraically gives **Fe3 = 0.700533** and **Mg# = 72.6609**; the 23O values
   (`1.716717`, `98.7058`) are unchanged. GeoVeriBench v0.2 freezes the corrected 13eCNK values.
   The upstream bug is reported in [beici-dev/minform#1](https://github.com/beici-dev/minform/issues/1);
   until the upstream repository/README is fixed and a new release is cut, this discrepancy is
   recorded here rather than silently changing provenance.

The v0.1 baseline and its raw run remain in git history/tag v0.1.0 as a historical record; v0.2
baseline results use the corrected references.

## External validation: status and protocol

**Status:** open. No external reviewer has independently reviewed the tasks or submitted a
validation report as of 2026-12-18. The repository publishes a turnkey protocol and an issue
template instead of claiming external validation that has not happened.

How the gap is being closed without inventing reviewers:

- **Independent implementation:** the harness above does not share the upstream calculation
  code, and one reference defect was already found and fixed.
- **Adversarial grader tests:** mutation, missing-key, empty, and garbage probes are part of the
  standard test suite and CI.
- **Reproducible public artifact:** frozen tasks, raw baseline outputs with grader checks, and a
  versioned release/archive on Zenodo at
  [10.5281/zenodo.25386952](https://doi.org/10.5281/zenodo.25386952) (v0.2.0; concept
  [10.5281/zenodo.25386951](https://doi.org/10.5281/zenodo.25386951)), archive file
  `geoveribench-v0.2.0.zip` (165,735 bytes, SHA-256
  `4e8c8977dfe0215cdc7fd6e0d3883a5558f8786638465d0a859734c3ed6c2f7f`).
- **Public call for review:** an open GitHub issue with a bounded checklist invites geoscientists
  and benchmark practitioners to verify or challenge specific tasks:
  <https://github.com/beici-dev/geoveribench/issues/1> (opened 2026-12-18; status open, no external
  reports received yet). Responses are recorded as-is; an empty response stays visibly empty.

### 30-minute external review protocol

1. Clone the repository at the release tag and install the package:

   ```bash
   python -m pip install -e .
   python -m pytest -q
   python scripts/validate_references.py
   ```

2. Pick one task per track from `tasks/` and solve it from the prompt alone, without reading
   `answers/`. Compare your answer with the frozen reference via
   `python -m geoveribench.cli grade <task_id> --response '<your JSON>'` (add `--debug` only after
   committing to your answer if you want to inspect expected values).
3. For a provenance-only task, open its cited source file and check that the prompt and reference
   faithfully quote the source, including units and qualifiers.
4. For a recomputed task, redo the calculation with an independent tool or by hand and compare
   within the stated tolerance.
5. Report results with the issue template:
   [`.github/ISSUE_TEMPLATE/validation_report.md`](.github/ISSUE_TEMPLATE/validation_report.md).
   A passing review, a disagreement about a convention, and a suspected error are equally useful;
   include the task ID, your value or wording, and how you derived it.

Validation reports are reviewed against the frozen references and source files; corrections get
a changelog entry, a version bump, and, where a reference changes, an explicit note of which
historical baseline is superseded. External validation status will only be marked complete when
independent reviews actually exist and are linked.
