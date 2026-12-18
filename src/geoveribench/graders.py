"""Deterministic graders for GeoVeriBench tasks.

A model response is expected to be a JSON object. Numeric fields are checked
against frozen reference values with explicit tolerances; concept fields are
checked by case-insensitive substring/alias matching; label fields are checked
by normalized exact match. The score is the weighted fraction of passed checks.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CheckResult:
    key: str
    kind: str
    passed: bool
    expected: Any = None
    got: Any = None
    weight: float = 1.0
    note: str = ""


@dataclass
class Grade:
    score: float
    passed: int
    total: int
    parse_error: str | None = None
    checks: list[CheckResult] = field(default_factory=list)

    def to_dict(self, include_expected: bool = True) -> dict[str, Any]:
        checks = []
        for c in self.checks:
            item = {
                "key": c.key,
                "kind": c.kind,
                "passed": c.passed,
                "got": c.got,
                "weight": c.weight,
                "note": c.note,
            }
            if include_expected:
                item["expected"] = c.expected
            checks.append(item)
        return {
            "score": round(self.score, 6),
            "passed": self.passed,
            "total": self.total,
            "parse_error": self.parse_error,
            "checks": checks,
        }


def extract_json(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Extract the first JSON object from a model response."""
    if not text or not text.strip():
        return None, "empty response"
    s = text.strip()
    # Strip markdown fences.
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
    s = re.sub(r"\s*```$", "", s)
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj, None
        return None, "response is not a JSON object"
    except json.JSONDecodeError:
        pass
    # Try to find a balanced object substring.
    start = s.find("{")
    if start < 0:
        return None, "no JSON object found"
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                candidate = s[start : i + 1]
                try:
                    obj = json.loads(candidate)
                    if isinstance(obj, dict):
                        return obj, None
                    return None, "response is not a JSON object"
                except json.JSONDecodeError as e:
                    return None, f"invalid JSON: {e}"
    return None, "unbalanced JSON object"


def _norm_label(v: Any) -> str:
    return re.sub(r"[\s_\-]+", "", str(v).strip().lower())


def _to_float(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", v.replace(",", ""))
        if m:
            try:
                return float(m.group(0))
            except ValueError:
                return None
    return None


def grade_response(response: str, answer: dict[str, Any]) -> Grade:
    obj, err = extract_json(response)
    checks: list[CheckResult] = []
    if obj is None:
        return Grade(score=0.0, passed=0, total=_count_checks(answer), parse_error=err)

    for spec in answer.get("numeric", []):
        key = spec["key"]
        expected = float(spec["value"])
        tol = float(spec.get("tol", 0.0))
        rel = spec.get("relative", False)
        weight = float(spec.get("weight", 1.0))
        got_raw = obj.get(key)
        got = _to_float(got_raw)
        if got is None or not math.isfinite(got):
            passed = False
            note = "missing or non-numeric"
        else:
            limit = tol * abs(expected) if rel else tol
            passed = abs(got - expected) <= limit + 1e-12
            note = "" if passed else f"outside tolerance {limit:g}"
        checks.append(CheckResult(key, "numeric", passed, expected, got_raw, weight, note))

    for spec in answer.get("concepts", []):
        key = spec["key"]
        aliases = [a.lower() for a in spec.get("any_of", [])]
        weight = float(spec.get("weight", 1.0))
        got_raw = obj.get(key)
        got = str(got_raw).lower() if got_raw is not None else ""
        passed = any(a in got for a in aliases) if aliases else False
        checks.append(CheckResult(key, "concept", passed, spec.get("any_of"), got_raw, weight,
                                  "" if passed else "concept not matched"))

    for spec in answer.get("labels", []):
        key = spec["key"]
        expected = spec["value"]
        weight = float(spec.get("weight", 1.0))
        got_raw = obj.get(key)
        passed = _norm_label(got_raw) == _norm_label(expected)
        checks.append(CheckResult(key, "label", passed, expected, got_raw, weight,
                                  "" if passed else "label mismatch"))

    for spec in answer.get("booleans", []):
        key = spec["key"]
        expected = bool(spec["value"])
        weight = float(spec.get("weight", 1.0))
        got_raw = obj.get(key)
        if isinstance(got_raw, bool):
            got = got_raw
        elif isinstance(got_raw, str):
            got = got_raw.strip().lower() in {"true", "yes", "1"}
        elif isinstance(got_raw, (int, float)):
            got = bool(got_raw)
        else:
            got = None
        passed = got is expected
        checks.append(CheckResult(key, "boolean", passed, expected, got_raw, weight,
                                  "" if passed else "boolean mismatch"))

    total_weight = sum(c.weight for c in checks) or 1.0
    passed_weight = sum(c.weight for c in checks if c.passed)
    return Grade(
        score=passed_weight / total_weight,
        passed=sum(1 for c in checks if c.passed),
        total=len(checks),
        checks=checks,
    )


def _count_checks(answer: dict[str, Any]) -> int:
    return sum(len(answer.get(k, [])) for k in ("numeric", "concepts", "labels", "booleans"))
