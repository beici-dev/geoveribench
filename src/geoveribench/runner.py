"""Model adapters and evaluation runner.

The core benchmark has no runtime dependencies. The `opencode` adapter shells
out to a local OpenCode server CLI so that credentials are never read or
printed by this package. The `openai` adapter uses an OpenAI-compatible endpoint
with an API key supplied by the user's environment.
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable

from .graders import grade_response
from .tasks import Task, load_answer, load_tasks

PROTOCOL_VERSION = "0.2"

SYSTEM_PROMPT = (
    "You are evaluated on verifiable geoscience tasks. Answer only with a single JSON object "
    "matching the requested keys. Do not include markdown, explanations, or extra keys. "
    "Use numeric values where numbers are requested. If uncertain, still provide your best "
    "estimate in the required JSON format."
)


@dataclass
class ModelSpec:
    provider: str
    id: str
    variant: str | None = None
    label: str | None = None

    @property
    def name(self) -> str:
        base = f"{self.provider}/{self.id}"
        if self.variant:
            base += f"#{self.variant}"
        return self.label or base


def opencode_generate(prompt: str, model: ModelSpec, cli: str | None = None, timeout: int = 180) -> str:
    cli = cli or os.environ.get("OPENCODE_CLI") or shutil.which("opencode") or shutil.which("opencode-cli")
    if not cli:
        raise RuntimeError("OpenCode CLI not found; set OPENCODE_CLI or use --adapter openai")
    body: dict[str, Any] = {"prompt": prompt, "model": {"providerID": model.provider, "id": model.id}}
    if model.variant:
        body["model"]["variant"] = model.variant
    p = subprocess.run(
        [cli, "api", "post", "/api/experimental/generate/text", "--data", json.dumps(body)],
        capture_output=True,
        timeout=timeout,
    )
    if p.returncode != 0:
        raise RuntimeError(f"OpenCode generate failed: {p.stderr.decode('utf-8', 'replace')[:400]}")
    data = json.loads(p.stdout.decode("utf-8", "replace"))
    return data.get("data", {}).get("text", "")


def openai_generate(prompt: str, model: ModelSpec, timeout: int = 180) -> str:
    try:
        from openai import OpenAI
    except ImportError as e:
        raise RuntimeError("install optional dependency: pip install geoveribench[openai]") from e
    base_url = os.environ.get("OPENAI_BASE_URL") or os.environ.get("OPENAI_API_BASE")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
    resp = client.chat.completions.create(
        model=model.id,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    return resp.choices[0].message.content or ""


def reference_generate(prompt: str, model: ModelSpec, timeout: int = 180) -> str:
    """Deterministic adapter for tests: returns the frozen reference answer."""
    # The runner passes task_id via model.label hack? Instead use closure in run().
    raise NotImplementedError("use make_reference_adapter(task_id)")


def make_reference_adapter(answer: dict[str, Any]) -> Callable[[str, ModelSpec, int], str]:
    def _gen(prompt: str, model: ModelSpec, timeout: int = 180) -> str:
        # Reconstruct a JSON object from the answer spec for smoke tests.
        obj: dict[str, Any] = {}
        for spec in answer.get("numeric", []):
            obj[spec["key"]] = spec["value"]
        for spec in answer.get("concepts", []):
            obj[spec["key"]] = spec.get("any_of", [""])[0]
        for spec in answer.get("labels", []):
            obj[spec["key"]] = spec["value"]
        for spec in answer.get("booleans", []):
            obj[spec["key"]] = spec["value"]
        return json.dumps(obj)
    return _gen


ADAPTERS = {
    "opencode": opencode_generate,
    "openai": openai_generate,
}


def build_prompt(task: Task) -> str:
    schema = json.dumps(task.answer_format, ensure_ascii=False, indent=2)
    return (
        f"{task.prompt}\n\n"
        f"Return only a JSON object with exactly these keys and value types:\n{schema}\n"
    )


def classify_error(error: str | None) -> str | None:
    """Classify a failed call for transparent reporting."""
    if not error:
        return None
    low = error.lower()
    if "timeoutexpired" in low or "timed out" in low or "timeout" in low:
        return "timeout"
    if re.search(r"\bhttp\s+\d{3}\b", low):
        return "http"
    return "other"


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _sample_sd(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    return math.sqrt(sum((x - m) ** 2 for x in values) / (len(values) - 1))


def _utcnow() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def run_evaluation(
    models: list[ModelSpec],
    adapter: str = "opencode",
    task_ids: list[str] | None = None,
    out_dir: Path | None = None,
    cli: str | None = None,
    delay: float = 0.2,
    reference: bool = False,
    timeout: int = 60,
    concurrency: int = 1,
    repeats: int = 1,
    retries: int = 0,
) -> dict[str, Any]:
    if repeats < 1:
        raise ValueError("repeats must be >= 1")
    if retries < 0:
        raise ValueError("retries must be >= 0")
    if concurrency < 1:
        raise ValueError("concurrency must be >= 1")
    tasks = load_tasks()
    if task_ids:
        wanted = set(task_ids)
        tasks = [t for t in tasks if t.id in wanted]
    gen = ADAPTERS[adapter]
    progress = bool(os.environ.get("GEOVERIBENCH_PROGRESS"))
    started_at = _utcnow()
    wall_start = time.time()
    # Freeze answers for the whole run so external edits cannot change grading mid-run.
    task_answers = {task.id: load_answer(task.id) for task in tasks}

    def _one(model: ModelSpec, task: Task, repeat: int) -> dict[str, Any]:
        answer = task_answers[task.id]
        prompt = build_prompt(task)
        started = time.time()
        error = None
        attempt_errors: list[str] = []
        retry_count = 0
        text = ""
        for attempt in range(retries + 1):
            try:
                if reference:
                    text = make_reference_adapter(answer)(prompt, model)
                elif adapter == "opencode":
                    text = gen(prompt, model, cli=cli, timeout=timeout)
                else:
                    text = gen(prompt, model, timeout=timeout)
                error = None
                break
            except Exception as e:
                error = f"{type(e).__name__}: {e}"
                attempt_errors.append(error)
                # Retries cover transport/HTTP errors only. Timeouts stay in the denominator as
                # model/harness latency failures and are not retried silently.
                if classify_error(error) == "http" and attempt < retries:
                    retry_count += 1
                    if delay:
                        time.sleep(delay)
                    continue
                break
        grade = grade_response(text, answer)
        if delay and not reference:
            time.sleep(delay)
        rec = {
            "model": model.name,
            "provider": model.provider,
            "model_id": model.id,
            "variant": model.variant,
            "task_id": task.id,
            "track": task.track,
            "repeat": repeat,
            "score": grade.score,
            "passed": grade.passed,
            "total": grade.total,
            "parse_error": grade.parse_error,
            "error": error,
            "error_kind": classify_error(error),
            "attempt_errors": attempt_errors,
            "retry_count": retry_count,
            "latency_s": round(time.time() - started, 3),
            "response": text,
            "checks": grade.to_dict()["checks"],
        }
        if progress:
            print(
                f"[eval] {model.name} {task.id} r{repeat + 1}/{repeats} "
                f"score={rec['score']:.3f} err={error or ''} ({rec['latency_s']}s)",
                file=sys.stderr,
                flush=True,
            )
        return rec

    jobs = [
        (model, task, repeat)
        for model in models
        for task in tasks
        for repeat in range(repeats)
    ]
    results: list[dict[str, Any]] = []
    if concurrency > 1 and not reference and len(jobs) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
            futures = [pool.submit(_one, m, t, r) for m, t, r in jobs]
            for fut in concurrent.futures.as_completed(futures):
                results.append(fut.result())
        order = {(m.name, t.id, r): i for i, (m, t, r) in enumerate(jobs)}
        results.sort(key=lambda rec: order.get((rec["model"], rec["task_id"], rec["repeat"]), 0))
    else:
        results = [_one(m, t, r) for m, t, r in jobs]
    summary = summarize(results)
    finished_at = _utcnow()
    payload = {
        "results": results,
        "summary": summary,
        "adapter": adapter,
        "reference": reference,
        "protocol": {
            "protocol_version": PROTOCOL_VERSION,
            "repeats": repeats,
            "retries": retries,
            "timeout_s": timeout,
            "concurrency": concurrency,
            "retry_policy": (
                "none: a failed call is scored zero and kept in the denominator"
                if retries == 0
                else f"up to {retries} retry call(s) for HTTP transport errors only; timeouts are not retried; all attempts are recorded"
            ),
            "scoring": "failed calls and parse failures score zero and remain in the denominator",
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_s": round(time.time() - wall_start, 3),
        },
    }
    summary["protocol_version"] = PROTOCOL_VERSION
    summary["repeats"] = repeats
    summary["retries"] = retries
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        (out_dir / f"run_{stamp}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out_dir / "leaderboard.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return payload


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-attempt results into a per-model snapshot.

    ``overall_ci95`` is a normal-approximation 95% interval across the per-task
    mean scores (not across individual attempts); with a single run and 12 or
    24 tasks it is a rough stability indicator, not a claim of precision.
    """
    by_model: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        by_model.setdefault(r["model"], []).append(r)
    rows = []
    for model, rs in by_model.items():
        track_scores: dict[str, list[float]] = {}
        by_task: dict[str, list[dict[str, Any]]] = {}
        for r in rs:
            track_scores.setdefault(r["track"], []).append(r["score"])
            by_task.setdefault(r["task_id"], []).append(r)
        scores = [float(r["score"]) for r in rs]
        overall = _mean(scores)
        task_means = [_mean([float(x["score"]) for x in items]) for items in by_task.values()]
        n_tasks = len(task_means)
        sd_tasks = _sample_sd(task_means)
        sem = sd_tasks / math.sqrt(n_tasks) if n_tasks else 0.0
        ci_low = max(0.0, overall - 1.96 * sem)
        ci_high = min(1.0, overall + 1.96 * sem)
        error_kinds = [classify_error(r.get("error")) for r in rs if r.get("error")]
        transport_errors_observed = sum(
            1 for r in rs for e in r.get("attempt_errors", []) if classify_error(e) == "http"
        )
        recovered_after_retry = sum(
            1 for r in rs if int(r.get("retry_count", 0)) > 0 and not r.get("error")
        )
        repeats_observed = max((int(r.get("repeat", 0)) + 1 for r in rs), default=1)
        task_stats = []
        for task_id in sorted(by_task):
            items = by_task[task_id]
            tscores = [float(x["score"]) for x in items]
            task_stats.append(
                {
                    "task_id": task_id,
                    "track": items[0]["track"],
                    "attempts": len(items),
                    "mean": round(_mean(tscores), 6),
                    "sd": round(_sample_sd(tscores), 6),
                    "min": round(min(tscores), 6),
                    "max": round(max(tscores), 6),
                    "errors": sum(1 for x in items if x.get("error")),
                }
            )
        rows.append(
            {
                "model": model,
                "overall": round(overall, 6),
                "attempts": len(rs),
                "tasks": n_tasks,
                "repeats": repeats_observed,
                "overall_sd_across_tasks": round(sd_tasks, 6),
                "overall_sem": round(sem, 6),
                "overall_ci95": [round(ci_low, 6), round(ci_high, 6)],
                "parse_errors": sum(1 for r in rs if r.get("parse_error")),
                "errors": sum(1 for r in rs if r.get("error")),
                "timeouts": error_kinds.count("timeout"),
                "http_errors": error_kinds.count("http"),
                "other_errors": error_kinds.count("other"),
                "error_rate": round(len(error_kinds) / len(rs), 6) if rs else 0.0,
                "retries_used": sum(int(r.get("retry_count", 0)) for r in rs),
                "transport_errors_observed": transport_errors_observed,
                "recovered_after_retry": recovered_after_retry,
                "tracks": {k: round(_mean(v), 6) for k, v in sorted(track_scores.items())},
                "mean_latency_s": round(_mean([float(r["latency_s"]) for r in rs]), 3) if rs else 0,
                "task_stats": task_stats,
            }
        )
    rows.sort(key=lambda x: (-x["overall"], x["model"]))
    return {
        "models": rows,
        "total_results": len(results),
        "summary_version": PROTOCOL_VERSION,
        "statistics_note": (
            "overall_ci95 is a normal-approximation interval across per-task mean scores; "
            "failed calls and parse failures remain in the denominator as zero scores"
        ),
    }
