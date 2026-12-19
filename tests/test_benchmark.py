"""Core tests for GeoVeriBench tasks, graders, runner, and MCP server."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from geoveribench.graders import extract_json, grade_response
from geoveribench import runner
from geoveribench.runner import ModelSpec, classify_error, make_reference_adapter, run_evaluation, summarize
from geoveribench.tasks import load_answer, load_tasks


def test_expected_task_count_and_tracks():
    tasks = load_tasks()
    assert len(tasks) == 27
    tracks = {t.track for t in tasks}
    assert tracks == {"mineralogy", "petrology", "ore-deposits"}
    assert len({t.id for t in tasks}) == len(tasks)
    for track in tracks:
        assert sum(1 for t in tasks if t.track == track) == 9


def test_task_answer_format_matches_answer_keys():
    for task in load_tasks():
        answer = load_answer(task.id)
        keys = {
            spec["key"]
            for kind in ("numeric", "concepts", "labels", "booleans")
            for spec in answer.get(kind, [])
        }
        assert set(task.answer_format) == keys, task.id


def test_summarize_repeated_attempts_and_error_kinds():
    results = []
    for rep in range(2):
        results.append({"model": "m", "task_id": "t1", "track": "mineralogy", "repeat": rep,
                        "score": 1.0, "parse_error": None, "error": None, "latency_s": 1.0})
        results.append({"model": "m", "task_id": "t1", "track": "mineralogy", "repeat": rep,
                        "score": 0.0, "parse_error": "empty response",
                        "error": "TimeoutExpired: x", "latency_s": 3.0})
        results.append({"model": "m", "task_id": "t2", "track": "petrology", "repeat": rep,
                        "score": 0.5, "parse_error": None, "error": None, "latency_s": 2.0})
    results.append({"model": "m", "task_id": "t2", "track": "petrology", "repeat": 0,
                    "score": 0.0, "parse_error": "empty response",
                    "error": "RuntimeError: HTTP 404", "latency_s": 1.0})
    s = summarize(results)
    row = s["models"][0]
    assert row["attempts"] == 7
    assert row["tasks"] == 2
    assert row["repeats"] == 2
    assert row["errors"] == 3
    assert row["timeouts"] == 2
    assert row["http_errors"] == 1
    assert row["parse_errors"] == 3
    assert len(row["task_stats"]) == 2
    low, high = row["overall_ci95"]
    assert 0.0 <= low <= row["overall"] <= high <= 1.0
    assert classify_error("TimeoutExpired: timed out") == "timeout"
    assert classify_error("RuntimeError: OpenCode generate failed: HTTP 404 Not Found") == "http"
    assert classify_error("ValueError: boom") == "other"
    assert classify_error(None) is None


def test_runner_repeats_and_retry_attempts(monkeypatch):
    payload = run_evaluation(
        models=[ModelSpec("reference", "answer")],
        adapter="opencode",
        reference=True,
        task_ids=["ore-001", "pet-004"],
        repeats=3,
        delay=0.0,
    )
    assert len(payload["results"]) == 6
    assert {r["repeat"] for r in payload["results"]} == {0, 1, 2}
    row = payload["summary"]["models"][0]
    assert row["attempts"] == 6 and row["tasks"] == 2 and row["repeats"] == 3
    assert row["overall"] == pytest.approx(1.0)
    assert payload["protocol"]["protocol_version"] == "0.2"
    assert payload["protocol"]["retries"] == 0

    calls = {"n": 0}
    answer = load_answer("min-003")
    good = make_reference_adapter(answer)("", ModelSpec("x", "y"))

    def flaky(prompt, model, timeout=180, cli=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("OpenCode generate failed: HTTP 502 Bad Gateway")
        return good

    monkeypatch.setitem(runner.ADAPTERS, "opencode", flaky)
    payload2 = run_evaluation(
        models=[ModelSpec("fake", "model")],
        adapter="opencode",
        reference=False,
        task_ids=["min-003"],
        retries=2,
        delay=0.0,
    )
    rec = payload2["results"][0]
    assert rec["error"] is None
    assert rec["retry_count"] == 1
    assert len(rec["attempt_errors"]) == 1
    assert rec["score"] == pytest.approx(1.0)
    row2 = payload2["summary"]["models"][0]
    assert row2["retries_used"] == 1
    assert row2["transport_errors_observed"] == 1
    assert row2["recovered_after_retry"] == 1

    timeout_calls = {"n": 0}

    def always_timeout(prompt, model, timeout=180, cli=None):
        timeout_calls["n"] += 1
        raise TimeoutError("simulated timeout")

    monkeypatch.setitem(runner.ADAPTERS, "opencode", always_timeout)
    payload3 = run_evaluation(
        models=[ModelSpec("fake", "model")],
        adapter="opencode",
        reference=False,
        task_ids=["min-003"],
        retries=2,
        delay=0.0,
    )
    rec3 = payload3["results"][0]
    assert timeout_calls["n"] == 1
    assert rec3["retry_count"] == 0
    assert rec3["error_kind"] == "timeout"
    assert rec3["score"] == 0.0

    with pytest.raises(ValueError):
        run_evaluation(models=[ModelSpec("x", "y")], adapter="opencode", reference=True, repeats=0, delay=0.0)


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
    assert row["tasks"] == 27
    assert row["attempts"] == 27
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
    assert len(listed) == 27
    task = json.loads(resps[3]["result"]["content"][0]["text"])
    assert task["id"] == "pet-001" and "answer_format" in task
    graded = json.loads(resps[4]["result"]["content"][0]["text"])
    assert graded["score"] == pytest.approx(1.0)
    assert all("expected" not in c for c in graded["checks"])


def test_mcp_grade_hides_expected_unless_debug():
    answer = load_answer("min-003")
    wrong = '{"fo_mol_percent": 12.5}'
    good = make_reference_adapter(answer)("", ModelSpec("x", "y"))
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "grade_answer", "arguments": {"task_id": "min-003", "response": wrong}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "grade_answer", "arguments": {"task_id": "min-003", "response": wrong, "debug": True}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "grade_answer", "arguments": {"task_id": "min-003", "response": good}}},
    ]
    resps = _stdio_mcp(msgs)
    hidden = json.loads(resps[1]["result"]["content"][0]["text"])
    debug = json.loads(resps[2]["result"]["content"][0]["text"])
    correct = json.loads(resps[3]["result"]["content"][0]["text"])
    assert hidden["score"] == 0.0 and all("expected" not in c for c in hidden["checks"])
    assert debug["checks"][0]["expected"] == 90.0
    assert correct["score"] == pytest.approx(1.0) and all("expected" not in c for c in correct["checks"])
