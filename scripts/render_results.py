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
        "| Model | Overall | Mineralogy | Petrology | Ore deposits | Tasks | Parse errors | Mean latency (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        t = r.get("tracks", {})
        lines.append(
            "| `{model}` | {overall:.3f} | {mineralogy:.3f} | {petrology:.3f} | {oredeposits:.3f} | {tasks} | {pe} | {lat:.2f} |".format(
                model=r["model"],
                overall=float(r.get("overall", 0.0)),
                mineralogy=float(t.get("mineralogy", 0.0)),
                petrology=float(t.get("petrology", 0.0)),
                oredeposits=float(t.get("ore-deposits", 0.0)),
                tasks=int(r.get("tasks", 0)),
                pe=int(r.get("parse_errors", 0)),
                lat=float(r.get("mean_latency_s", 0.0)),
            )
        )
    lines.append("")
    text = "\n".join(lines)
    out = ROOT / "results" / "BASELINE.md"
    out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
