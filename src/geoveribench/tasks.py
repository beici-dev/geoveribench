"""Task loading and schema validation."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TASK_DIR = ROOT / "tasks"
ANSWER_DIR = ROOT / "answers"

TRACKS = ("mineralogy", "petrology", "ore-deposits")


@dataclass(frozen=True)
class Task:
    id: str
    track: str
    title: str
    difficulty: str
    prompt: str
    answer_format: dict[str, Any]
    source: dict[str, Any]
    tags: tuple[str, ...]

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Task":
        required = {"id", "track", "title", "prompt", "answer_format"}
        missing = required - set(d)
        if missing:
            raise ValueError(f"task missing fields: {sorted(missing)}")
        if d["track"] not in TRACKS:
            raise ValueError(f"unknown track: {d['track']}")
        return cls(
            id=d["id"],
            track=d["track"],
            title=d["title"],
            difficulty=d.get("difficulty", "core"),
            prompt=d["prompt"],
            answer_format=d["answer_format"],
            source=d.get("source", {}),
            tags=tuple(d.get("tags", [])),
        )


def load_tasks(directory: Path | None = None) -> list[Task]:
    directory = directory or TASK_DIR
    tasks = []
    for p in sorted(directory.glob("*.json")):
        tasks.append(Task.from_dict(json.loads(p.read_text(encoding="utf-8"))))
    ids = [t.id for t in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate task ids")
    return tasks


def load_answer(task_id: str, directory: Path | None = None) -> dict[str, Any]:
    directory = directory or ANSWER_DIR
    p = directory / f"{task_id}.json"
    if not p.exists():
        raise FileNotFoundError(f"missing answer for {task_id}")
    return json.loads(p.read_text(encoding="utf-8"))


def task_by_id(task_id: str) -> Task:
    for t in load_tasks():
        if t.id == task_id:
            return t
    raise KeyError(task_id)
