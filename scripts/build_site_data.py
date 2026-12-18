# -*- coding: utf-8 -*-
"""Build site/data.json from committed tasks and results/leaderboard.json."""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    from geoveribench.tasks import load_tasks

    tasks = [
        {
            "id": t.id,
            "track": t.track,
            "title": t.title,
            "difficulty": t.difficulty,
            "tags": list(t.tags),
        }
        for t in load_tasks()
    ]
    lb = ROOT / "results" / "leaderboard.json"
    leaderboard = json.loads(lb.read_text(encoding="utf-8")) if lb.exists() else {"models": []}
    data = {
        "tasks": tasks,
        "leaderboard": leaderboard,
        "leaderboard_protocol_version": leaderboard.get("protocol_version") or leaderboard.get("summary_version") or "0.1",
        "generated_at": time.strftime("%Y-%m-%d"),
        "source": "results/leaderboard.json",
    }
    out = ROOT / "site" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(tasks)} tasks, {len(leaderboard.get('models', []))} models)")


if __name__ == "__main__":
    main()
