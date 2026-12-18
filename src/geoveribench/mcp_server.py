"""Minimal MCP stdio server for GeoVeriBench.

Implements the JSON-RPC 2.0 subset used by MCP clients: initialize,
notifications/initialized, tools/list, tools/call. No external dependencies.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from . import __version__
from .graders import grade_response
from .tasks import load_answer, load_tasks, task_by_id

TOOLS = [
    {
        "name": "list_tasks",
        "description": "List GeoVeriBench tasks with track, difficulty, and title.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_task",
        "description": "Get the public prompt and answer schema for one task. Reference answers are not exposed.",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "string"}},
            "required": ["task_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "grade_answer",
        "description": (
            "Grade a model JSON response against the frozen reference answer. Per-check expected "
            "values are hidden by default; pass debug=true only for local debugging, never as an "
            "iterative oracle during model evaluation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "response": {"type": "string"},
                "debug": {"type": "boolean", "default": False},
            },
            "required": ["task_id", "response"],
            "additionalProperties": False,
        },
    },
    {
        "name": "leaderboard",
        "description": "Return the latest local leaderboard summary if present.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def _result(id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id, "result": result}


def _error(id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}


def handle(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    mid = msg.get("id")
    params = msg.get("params") or {}
    if method == "initialize":
        return _result(mid, {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "geoveribench", "version": __version__},
        })
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return _result(mid, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "list_tasks":
                data = [
                    {"id": t.id, "track": t.track, "difficulty": t.difficulty, "title": t.title, "tags": list(t.tags)}
                    for t in load_tasks()
                ]
            elif name == "get_task":
                t = task_by_id(args["task_id"])
                data = {"id": t.id, "track": t.track, "title": t.title, "prompt": t.prompt, "answer_format": t.answer_format, "source": t.source}
            elif name == "grade_answer":
                answer = load_answer(args["task_id"])
                data = grade_response(args["response"], answer).to_dict(
                    include_expected=bool(args.get("debug", False))
                )
            elif name == "leaderboard":
                from pathlib import Path
                p = Path("results/leaderboard.json")
                data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"models": [], "note": "no local leaderboard"}
            else:
                return _error(mid, -32602, f"unknown tool: {name}")
            return _result(mid, {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]})
        except Exception as e:
            return _result(mid, {"content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True})
    if mid is None:
        return None
    return _error(mid, -32601, f"method not found: {method}")


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(_error(None, -32700, "parse error")) + "\n")
            sys.stdout.flush()
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
