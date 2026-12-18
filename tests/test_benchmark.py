"""Core tests for GeoVeriBench tasks, graders, runner, and MCP server."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from geoveribench.graders import extract_json, grade_response
from geoveribench.runner import ModelSpec, make_reference_adapter, run_evaluation
from geoveribench.tasks import load_answer, load_tasks


def test_expected_task_count_and_tracks():
    tasks = load_tasks()
    assert len(tasks) == 12
    tracks = {t.track for t in tasks}
    assert tracks == {"mineralogy", "petrology", "ore-deposits"}
    assert len({t.id for t in tasks}) == len(tasks)


@pytest.mark.parametrize("task", load_tasks(), ids=lambda t: t.id)
def test_reference_answers_score_perfect(task):
    answer = load_answer(task.id)
    ref = make_reference_adapter(answer)(task.prompt, ModelSpec("x", "y"))
    grade = grade_response(ref, answer)
    assert grade.score == pytest.approx(1.0)
    assert grade.passed == grade.total > 0


@pytest.mark.parametrize("task", load_tasks(), ids=lambda t: t.id)
def test_empty_and_garbage_score_zero(task):
    answer = load_answer(task.id)
    assert grade_response("", answer).score == 0.0
    assert grade_response("I am not JSON", answer).score == 0.0


def test_json_extraction_tolerates_markdown_fences_and_prose():
    obj, err = extract_json('Here is the answer:\n```json\n{"quartz": 28.0}\n```\n')
    assert err is None and obj == {"quartz": 28.0}
    obj, err = extract_json('prefix {"a": {"b": 1}} suffix')
    assert err is None and obj == {"a": {"b": 1}}


def test_partial_credit_and_numeric_tolerance():
    answer = {
        "numeric": [{"key": "a", "value": 10.0, "tol": 0.5}, {"key": "b", "value": 2.0, "tol": 0.1}],
        "concepts": [{"key": "c", "any_of": ["conditional lower bound", "conditionally"]}],
        "labels": [{"key": "d", "value": "rhyolite"}],
        "booleans": [{"key": "e", "value": True}],
    }
    grade = grade_response('{"a": 10.4, "b": 5.0, "c": "A conditional lower bound", "d": "Rhyolite", "e": "true"}', answer)
    assert grade.passed == 4
    assert grade.total == 5
    assert grade.score == pytest.approx(0.8)


def test_reference_runner_reports_perfect_scores():
    payload = run_evaluation(
        models=[ModelSpec("reference", "answer")],
        adapter="opencode",
        reference=True,
        out_dir=None,
        delay=0.0,
    )
    row = payload["summary"]["models"][0]
    assert row["overall"] == pytest.approx(1.0)
    assert row["tasks"] == 12
    assert row["parse_errors"] == 0


def _stdio_mcp(messages):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src") + os.pathsep + env.get("PYTHONPATH", "")
    p = subprocess.Popen(
        [sys.executable, "-m", "geoveribench.mcp_server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
    )
    raw = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in messages)
    out, err = p.communicate(raw, timeout=30)
    assert p.returncode == 0, err
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def test_mcp_server_initialize_list_and_grade():
    answer = load_answer("pet-001")
    good = make_reference_adapter(answer)("", ModelSpec("x", "y"))
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_tasks", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_task", "arguments": {"task_id": "pet-001"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "grade_answer", "arguments": {"task_id": "pet-001", "response": good}}},
    ]
    resps = _stdio_mcp(msgs)
    assert len(resps) == 5
    assert resps[0]["result"]["serverInfo"]["name"] == "geoveribench"
    tool_names = {t["name"] for t in resps[1]["result"]["tools"]}
    assert {"list_tasks", "get_task", "grade_answer", "leaderboard"} <= tool_names
    listed = json.loads(resps[2]["result"]["content"][0]["text"])
    assert len(listed) == 12
    task = json.loads(resps[3]["result"]["content"][0]["text"])
    assert task["id"] == "pet-001" and "answer_format" in task
    graded = json.loads(resps[4]["result"]["content"][0]["text"])
    assert graded["score"] == pytest.approx(1.0)
