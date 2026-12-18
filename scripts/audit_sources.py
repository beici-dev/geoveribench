# -*- coding: utf-8 -*-
"""Source-fidelity audit for report-constant GeoVeriBench references.

Not an independent recomputation of the upstream models: this script checks that the
prompt/reference constants for the report-based ore-deposit tasks match the cited
upstream result files at local checkouts, and records SHA-256 hashes of those files.
It is optional because CI does not check out the upstream repositories.

Usage:
    python scripts/audit_sources.py --spatial-cv-lab D:\\spatial-cv-lab \\
        --ore-aggregation D:\\beici-repos\\ore-aggregation
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geoveribench.tasks import load_answer, task_by_id  # noqa: E402


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _numeric(answer: dict[str, Any], key: str) -> float:
    for spec in answer.get("numeric", []):
        if spec["key"] == key:
            return float(spec["value"])
    raise KeyError(key)


def _tol(answer: dict[str, Any], key: str) -> float:
    for spec in answer.get("numeric", []):
        if spec["key"] == key:
            return float(spec.get("tol", 0.0))
    raise KeyError(key)


def audit(
    spatial_cv_lab: Path | None,
    ore_aggregation: Path | None,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    files: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    def note_file(path: Path) -> None:
        files.append({"path": str(path), "bytes": path.stat().st_size, "sha256": _sha256(path)})

    if spatial_cv_lab is not None:
        base = Path(spatial_cv_lab)
        stats_path = base / "out" / "paper_stats.json"
        cal_path = base / "out" / "california.json"
        if stats_path.exists():
            note_file(stats_path)
            stats = json.loads(stats_path.read_text(encoding="utf-8"))
            ans2 = load_answer("ore-002")
            expected = _numeric(ans2, "tost_p")
            source = float(stats["independent_tost_p"])
            check("ore-002 tost_p matches spatial-cv-lab/out/paper_stats.json",
                  abs(source - expected) <= _tol(ans2, "tost_p"),
                  f"source={source!r}, answer={expected}, tol={_tol(ans2, 'tost_p')}")
            prompt2 = task_by_id("ore-002").prompt
            check("ore-002 prompt quotes source mean and p-value",
                  "+0.0004" in prompt2 and "8.4e-5" in prompt2
                  and abs(float(stats["independent_mean"]) - 0.0004) < 1e-12,
                  f"source mean={stats['independent_mean']}, tost_p={source}")
            ans7 = load_answer("ore-007")
            slope = float(stats["structured_slope"])
            check("ore-007 slope matches spatial-cv-lab/out/paper_stats.json",
                  abs(slope - 0.00139) < 1e-12
                  and abs(20.0 * slope - _numeric(ans7, "predicted_increase")) <= _tol(ans7, "predicted_increase"),
                  f"source slope={slope}, answer predicted={_numeric(ans7, 'predicted_increase')}")
            p_int = float(stats["interaction_structured_block_p"])
            check("ore-007 block-interaction p rounds to prompt 0.53",
                  round(p_int, 2) == 0.53 and "p = 0.53" in task_by_id("ore-007").prompt,
                  f"source p={p_int}")
        else:
            check("spatial-cv-lab paper_stats.json present", False, str(stats_path))
        if cal_path.exists():
            note_file(cal_path)
            cal = json.loads(cal_path.read_text(encoding="utf-8"))
            grid = {row["grid"]: float(row["locatability"]) for row in cal.get("grid_dependence", [])}
            prompt8 = task_by_id("ore-008").prompt
            check("ore-008 grid locatability values match california.json",
                  abs(grid.get("2x2", 0.0) - 1.76) < 1e-12
                  and abs(grid.get("40x40", 0.0) - 3.72) < 1e-12
                  and "1.76 (2x2 grid)" in prompt8 and "3.72 (40x40 grid)" in prompt8,
                  f"2x2={grid.get('2x2')}, 40x40={grid.get('40x40')}")
            ans8 = load_answer("ore-008")
            check("ore-008 ratio matches source values",
                  abs(grid["40x40"] / grid["2x2"] - _numeric(ans8, "locatability_ratio")) <= _tol(ans8, "locatability_ratio"),
                  f"computed={grid['40x40'] / grid['2x2']:.6f}")
        else:
            check("spatial-cv-lab california.json present", False, str(cal_path))

    if ore_aggregation is not None:
        base = Path(ore_aggregation)
        summary_path = base / "i6_channelization_bound" / "round4_2d_resuspension" / "results" / "round4_summary.json"
        csv_path = base / "i6_channelization_bound" / "round4_2d_resuspension" / "results" / "round4_no_resuspension_H.csv"
        if summary_path.exists():
            note_file(summary_path)
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            ans3 = load_answer("ore-003")
            no_res = float(summary["best_no_resuspension_yield"]["mean_y_down"])
            check("ore-003 max downstream yield matches round4_summary.json",
                  abs(no_res - _numeric(ans3, "max_downstream_yield")) <= _tol(ans3, "max_downstream_yield"),
                  f"source={no_res!r}, answer={_numeric(ans3, 'max_downstream_yield')!r}")
            if csv_path.exists():
                note_file(csv_path)
                import csv
                with csv_path.open(encoding="utf-8", newline="") as handle:
                    vals = [float(row["mean_y_down"]) for row in csv.DictReader(handle)]
                csv_max = max(vals)
                check("ore-003 no-resuspension CSV max consistent with summary",
                      abs(csv_max - no_res) <= max(abs(no_res) * 0.05, 1e-13),
                      f"csv_max={csv_max!r}, summary={no_res!r}")
            best = float(summary["best_resuspended_yield"]["mean_y_down"])
            with_fperm = float(summary["best_yield_with_fperm_le1"]["max_y_down"])
            prompt4 = task_by_id("ore-004").prompt
            check("ore-004 resuspension yields in reported 0.195-0.199 range (rounded to 3 dp)",
                  0.1945 <= best <= 0.1995 and 0.1945 <= with_fperm <= 0.1995
                  and "0.195-0.199" in prompt4,
                  f"best_resuspended={best!r}, best_fperm_le1={with_fperm!r}")
            check("ore-004 low-permeability regime values present",
                  float(summary["best_yield_with_fperm_le1"]["f_perm"]) > 0,
                  f"f_perm={summary['best_yield_with_fperm_le1']['f_perm']!r}, "
                  f"lambda={summary['best_yield_with_fperm_le1']['lambda_m-1']!r}")
        else:
            check("ore-aggregation round4_summary.json present", False, str(summary_path))

    return {"ok": all(c["passed"] for c in checks), "checks": checks, "files": files}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spatial-cv-lab", default=os.environ.get("SPATIAL_CV_LAB_DIR"))
    parser.add_argument("--ore-aggregation", default=os.environ.get("ORE_AGGREGATION_DIR"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.spatial_cv_lab and not args.ore_aggregation:
        print("source audit skipped: pass --spatial-cv-lab and/or --ore-aggregation (or env vars)")
        return 0
    report = audit(
        Path(args.spatial_cv_lab) if args.spatial_cv_lab else None,
        Path(args.ore_aggregation) if args.ore_aggregation else None,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for path in report["files"]:
            print(f"file {path['path']} bytes={path['bytes']} sha256={path['sha256']}")
        for c in report["checks"]:
            print(f"[{'ok' if c['passed'] else 'FAIL'}] {c['name']}: {c['detail']}")
        print("SOURCE AUDIT:", "PASS" if report["ok"] else "FAIL")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
