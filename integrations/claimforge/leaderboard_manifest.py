"""Export a claimforge manifest from GeoVeriBench's committed leaderboard.

This is a thin, read-only adapter: it does not import claimforge and does not
judge values. It flattens nested leaderboard fields into claimforge's
``{slot: {"value": float, "source": str}}`` manifest format so
``claimforge audit`` can check that decimals in a benchmark brief match the
committed results.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

DEFAULT_LEADERBOARD = Path("results/leaderboard.json")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def _add(manifest: dict[str, dict[str, Any]], name: str, value: Any, source: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return
    manifest[name] = {"value": float(value), "source": source}


def manifest_from_leaderboard(
    leaderboard: dict[str, Any],
    source: str = "results/leaderboard.json",
) -> dict[str, dict[str, Any]]:
    """Flatten a leaderboard summary into claimforge manifest entries."""
    models = leaderboard.get("models")
    if not isinstance(models, list) or not models:
        raise ValueError("leaderboard must contain a non-empty 'models' list")

    manifest: dict[str, dict[str, Any]] = {}
    if "total_results" in leaderboard:
        _add(manifest, "benchmark.total_results", leaderboard["total_results"],
             f"{source}:total_results")

    for row in models:
        if not isinstance(row, dict):
            raise ValueError("each leaderboard model row must be an object")
        model = row.get("model")
        if not isinstance(model, str) or not model:
            raise ValueError("each leaderboard model row needs a non-empty 'model'")
        prefix = f"leaderboard.{_slug(model)}"
        for field in ("overall", "tasks", "parse_errors", "errors", "mean_latency_s"):
            if field in row:
                _add(manifest, f"{prefix}.{field}", row[field], f"{source}:{model}.{field}")
        tracks = row.get("tracks") or {}
        if not isinstance(tracks, dict):
            raise ValueError(f"{model}: 'tracks' must be an object")
        for track, value in sorted(tracks.items()):
            _add(manifest, f"{prefix}.track_{_slug(track)}", value,
                 f"{source}:{model}.tracks.{track}")

    if not manifest:
        raise ValueError("no numeric values found in leaderboard")
    return manifest


def manifest_json(manifest: dict[str, dict[str, Any]]) -> str:
    return json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leaderboard", default=str(DEFAULT_LEADERBOARD))
    parser.add_argument("--out", help="write manifest here (default: stdout)")
    args = parser.parse_args(argv)

    data = json.loads(Path(args.leaderboard).read_text(encoding="utf-8"))
    source = args.leaderboard.replace("\\", "/")
    text = manifest_json(manifest_from_leaderboard(data, source=source))
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"{args.out}: {len(json.loads(text))} slots from {args.leaderboard}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
