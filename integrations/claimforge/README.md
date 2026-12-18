# claimforge companion: numeric-provenance audit for benchmark prose

[claimforge](https://github.com/beici-dev/claimforge) is a separate project (AGPL-3.0-or-later;
not bundled here) that refuses a manuscript when a decimal has no source in a manifest. It is a
useful companion to GeoVeriBench: GeoVeriBench checks whether a model's **answers** are correct
against frozen deterministic references; claimforge checks whether the **numbers you write about
the benchmark** exist in the committed results.

The boundary is explicit: claimforge proves **provenance, not truth**, and it checks decimals,
not integers. It does not grade geoscience answers.

## What is in this folder

| file | purpose |
|---|---|
| `leaderboard_manifest.py` | flatten `results/leaderboard.json` into a claimforge manifest (`{slot: {value, source}}`); read-only, no claimforge import |
| `allowlist.txt` | allows the model-identifier tokens `5.3` and `4.1` in model names, with reasons; they are not results |
| `BENCHMARK_BRIEF.md` | a short honest summary of the committed baseline, using only decimals present in the leaderboard |

## Use

From the repository root:

```bash
python integrations/claimforge/leaderboard_manifest.py \
  --leaderboard results/leaderboard.json \
  --out /tmp/gvb_manifest.json

claimforge audit integrations/claimforge/BENCHMARK_BRIEF.md \
  -m /tmp/gvb_manifest.json \
  --allowlist integrations/claimforge/allowlist.txt
```

Set `CLAIMFORGE_CLI` to the claimforge executable if it is not on `PATH`. The manifest maps
every metric to its source, for example:

```json
{
  "leaderboard.opencode_go_glm_5_3_high.overall": {
    "source": "results/leaderboard.json:opencode-go/glm-5.3#high.overall",
    "value": 0.618056
  }
}
```

## Local verification record

Verified locally on 2026-12-18 against claimforge `1.3.0` with the committed leaderboard:

- `leaderboard_manifest.py` produced **64 slots** from the v0.2 `results/leaderboard.json`
  (three models, including attempts, intervals, error taxonomy, and transport-retry fields).
- `claimforge audit integrations/claimforge/BENCHMARK_BRIEF.md -m <manifest> --allowlist integrations/claimforge/allowlist.txt`
  returned **PASS**: `numbers.checked = 23`, `numbers.unexplained = 0`, `claims.checks = 4`,
  `claims.triggered = 0`, `issues = []`, exit code 0.
- A tampered copy with one decimal replaced by an unknown value returned **REJECT**:
  `unexplained = 1`, issue `unexplained_number`, exit code 1. The optional pytest tests exercise
  both directions when `CLAIMFORGE_CLI` is set (verified locally with claimforge 1.3.0).

Run the optional live tests with:

```bash
CLAIMFORGE_CLI=/path/to/claimforge python -m pytest -q tests/test_integrations.py
```

Without `CLAIMFORGE_CLI` (and with no `claimforge` on `PATH`) the live audit tests are skipped;
the manifest and brief consistency tests still run in CI.

## Honest status and limitations

- There is no claimforge MCP server in v1.3.0; claimforge ships a CLI and an OpenCode plugin.
  This integration is therefore a CLI manifest adapter plus tests, not a merged MCP runtime.
- Nothing from claimforge is vendored or imported here, which keeps licensing clean; installing
  claimforge is a separate optional step for the user.
- The manifest exporter forwards whatever numbers are in `results/leaderboard.json`. It does not
  detect fabricated leaderboard values — deterministic task grading and committed raw runs do that.
- The brief's decimals are tied to the committed baseline snapshot; if the leaderboard changes,
  regenerate the manifest and update the brief deliberately rather than hand-editing digits.
