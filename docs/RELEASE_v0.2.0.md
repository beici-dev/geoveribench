# GeoVeriBench v0.2.0

Repeated-run protocol, 24 tasks, independent reference validation, and a cleaned-up MCP grading
interface.

- DOI: [10.5281/zenodo.25386952](https://doi.org/10.5281/zenodo.25386952) (v0.2.0; concept DOI: [10.5281/zenodo.25386951](https://doi.org/10.5281/zenodo.25386951))
- Live site: https://beici-dev.github.io/geoveribench/
- External validation call: https://github.com/beici-dev/geoveribench/issues/1 (open; no external reports received yet)
- Protocol: [`docs/PROTOCOL.md`](PROTOCOL.md)
- Validation status: [`VALIDATION.md`](../VALIDATION.md)

## Highlights

- **24 tasks in 3 tracks (8 each):** pyroxene Wo-En-Fs, garnet Alm-Prp, ternary feldspar,
  fluorine-bearing amphibole, A/CNK, molar Mg#, chondrite REE, IUGS TAS fields, cross-domain
  spatial-CV inflation arithmetic, block-size dependence, factorial interaction, and
  grid-dependent locatability added to the original 12 tasks.
- **Protocol v0.2:** 3 repeats per (model, task), per-call timeout 90 s, up to 2 retries for HTTP
  transport errors only (timeouts never retried), task-level normal-approximation 95% intervals,
  complete error/retry accounting, and frozen references during a run.
- **Baseline snapshot:** 3 models × 24 tasks × 3 repeats = 216 attempts

  | Model | Overall | 95% CI (task means) | Errors (timeout / HTTP / other) |
  |---|---:|---:|---:|
  | `opencode-go/hy4-flash#high` | 0.694 | [0.520, 0.869] | 18 (18 / 0 / 0) |
  | `opencode-go/glm-5.3#high` | 0.684 | [0.526, 0.843] | 17 (17 / 0 / 0) |
  | `opencode-go/deepseek-v4.1-flash#high` | 0.674 | [0.494, 0.853] | 18 (18 / 0 / 0) |

  Intervals overlap broadly; this is a single snapshot, not a stable ranking. All 53 final
  errors were timeouts; one HTTP transport error was observed and recovered by one retry.
- **Independent validation:** `scripts/validate_references.py` recomputes 34 checks across 18
  tasks without importing `minform` or `petrocalc`, and runs 56 discrimination mutations
  (0 failures). It found and corrected two v0.1 reference defects:
  - `min-004` An: 50.0 → **48.508792 mol%**
  - `min-001` 13eCNK Fe3/Mg#: 0.878055/76.0349 → **0.700533/72.6609** (upstream report:
    <https://github.com/beici-dev/minform/issues/1>)

  Six tasks remain provenance-only and are listed explicitly in `VALIDATION.md`.
- **MCP safety:** `grade_answer` hides per-check expected values by default; `debug=true` is for
  local debugging only and the agent skill documents it.
- **claimforge companion:** manifest adapter + baseline brief; local claimforge 1.3.0 audit PASS
  (23 decimals checked, 0 unexplained, 64-slot manifest); tampered decimal -> REJECT.
- **External validation:** open, not claimed. The 30-minute review protocol and issue template
  are in `VALIDATION.md` and `.github/ISSUE_TEMPLATE/validation_report.md`.

## Notes

- v0.1 raw baseline (`results/run_20261218-182433.json`, tag `v0.1.0`) is preserved as history;
  scores are not directly comparable on `min-001` and `min-004` because of the reference
  corrections above.
- A no-retry high-concurrency pilot is preserved under `results/pilots/`; it is not the baseline.
