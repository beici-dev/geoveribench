"""Model adapters and evaluation runner.

The core benchmark has no runtime dependencies. The `opencode` adapter shells
out to a local OpenCode server CLI so that credentials are never read or
printed by this package. The `openai` adapter uses an OpenAI-compatible endpoint
with an API key supplied by the user's environment.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .graders import grade_response
from .tasks import Task, load_answer, load_tasks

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
) -> dict[str, Any]:
    tasks = load_tasks()
    if task_ids:
        tasks = [t for t in tasks if t.id in set(task_ids)]
    gen = ADAPTERS[adapter]
    progress = bool(os.environ.get("GEOVERIBENCH_PROGRESS"))

    def _one(model: ModelSpec, task: Task) -> dict[str, Any]:
        answer = load_answer(task.id)
        prompt = build_prompt(task)
        started = time.time()
        error = None
        text = ""
        try:
            if reference:
                text = make_reference_adapter(answer)(prompt, model)
            elif adapter == "opencode":
                text = gen(prompt, model, cli=cli, timeout=timeout)
            else:
                text = gen(prompt, model, timeout=timeout)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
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
            "score": grade.score,
            "passed": grade.passed,
            "total": grade.total,
            "parse_error": grade.parse_error,
            "error": error,
            "latency_s": round(time.time() - started, 3),
            "response": text,
            "checks": grade.to_dict()["checks"],
        }
        if progress:
            print(f"[eval] {model.name} {task.id} score={rec['score']:.3f} err={error or ''} ({rec['latency_s']}s)", file=sys.stderr, flush=True)
        return rec

    jobs = [(model, task) for model in models for task in tasks]
    results: list[dict[str, Any]] = []
    if concurrency > 1 and not reference and len(jobs) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
            futures = [pool.submit(_one, m, t) for m, t in jobs]
            for fut in concurrent.futures.as_completed(futures):
                results.append(fut.result())
        order = {(m.name, t.id): i for i, (m, t) in enumerate(jobs)}
        results.sort(key=lambda r: order.get((r["model"], r["task_id"]), 0))
    else:
        results = [_one(m, t) for m, t in jobs]
    summary = summarize(results)
    payload = {"results": results, "summary": summary, "adapter": adapter, "reference": reference}
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        (out_dir / f"run_{stamp}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "leaderboard.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_model: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        by_model.setdefault(r["model"], []).append(r)
    rows = []
    for model, rs in by_model.items():
        track_scores: dict[str, list[float]] = {}
        for r in rs:
            track_scores.setdefault(r["track"], []).append(r["score"])
        overall = sum(r["score"] for r in rs) / len(rs) if rs else 0.0
        rows.append(
            {
                "model": model,
                "overall": round(overall, 6),
                "tasks": len(rs),
                "parse_errors": sum(1 for r in rs if r["parse_error"]),
                "errors": sum(1 for r in rs if r["error"]),
                "tracks": {k: round(sum(v) / len(v), 6) for k, v in sorted(track_scores.items())},
                "mean_latency_s": round(sum(r["latency_s"] for r in rs) / len(rs), 3) if rs else 0,
            }
        )
    rows.sort(key=lambda x: (-x["overall"], x["model"]))
    return {"models": rows, "total_results": len(results)}
