# -*- coding: utf-8 -*-
"""Render the committed leaderboard into a compact Markdown report.

Reads `results/leaderboard.json` (written by `geoveribench run`) and prints a
truthful per-model / per-track table. No numbers are typed by hand.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    p = ROOT / "results" / "leaderboard.json"
    if not p.exists():
        raise SystemExit("results/leaderboard.json missing; run an evaluation first")
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data.get("models", [])
    lines = [
        "### Baseline leaderboard (auto-generated from `results/leaderboard.json`)",
        "",
        "| Model | Overall | 95% CI (task means) | Mineralogy | Petrology | Ore deposits | Attempts | Errors (timeout / HTTP / other) | Mean latency (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        t = r.get("tracks", {})
        ci = r.get("overall_ci95")
        ci_text = f"[{ci[0]:.3f}, {ci[1]:.3f}]" if isinstance(ci, list) and len(ci) == 2 else "—"
        attempts = r.get("attempts", r.get("tasks", 0))
        errors = r.get("errors", 0)
        err_text = (
            f"{errors} ({r.get('timeouts', 0)} / {r.get('http_errors', 0)} / {r.get('other_errors', 0)})"
            if "timeouts" in r else str(errors)
        )
        lines.append(
            "| `{model}` | {overall:.3f} | {ci_text} | {mineralogy:.3f} | {petrology:.3f} | {oredeposits:.3f} | {attempts} | {err_text} | {lat:.2f} |".format(
                model=r["model"],
                overall=float(r.get("overall", 0.0)),
                ci_text=ci_text,
                mineralogy=float(t.get("mineralogy", 0.0)),
                petrology=float(t.get("petrology", 0.0)),
                oredeposits=float(t.get("ore-deposits", 0.0)),
                attempts=int(attempts),
                err_text=err_text,
                lat=float(r.get("mean_latency_s", 0.0)),
            )
        )
    retries_used = sum(int(r.get("retries_used", 0)) for r in rows)
    transport_observed = sum(int(r.get("transport_errors_observed", 0)) for r in rows)
    recovered = sum(int(r.get("recovered_after_retry", 0)) for r in rows)
    lines += [
        "",
        "Protocol: summary v{ver}; repeats per task: {rep}; HTTP-transport retry limit: {ret}. "
        "Retry calls used: {used} (HTTP transport errors observed: {obs}, recovered after retry: {rec}). "
        "Failed calls and parse failures remain in the denominator as zero scores. 95% CI is a normal "
        "approximation across per-task mean scores, not a stable ranking.".format(
            ver=data.get("summary_version", "0.1"),
            rep=data.get("repeats", 1),
            ret=data.get("retries", 0),
            used=retries_used,
            obs=transport_observed,
            rec=recovered,
        ),
    ]
    text = "\n".join(lines)
    out = ROOT / "results" / "BASELINE.md"
    out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
