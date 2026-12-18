"""Tests for companion integrations: claimforge manifest/brief and agent skill."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLAIMFORGE = os.environ.get("CLAIMFORGE_CLI") or shutil.which("claimforge")
DECIMAL = re.compile(r"(?<![\d.])(\d+\.\d{1,4})(?![\d])")

MANIFEST_SCRIPT = ROOT / "integrations" / "claimforge" / "leaderboard_manifest.py"
ALLOWLIST = ROOT / "integrations" / "claimforge" / "allowlist.txt"
BRIEF = ROOT / "integrations" / "claimforge" / "BENCHMARK_BRIEF.md"
SKILL = ROOT / "integrations" / "agent-skill" / "geoveribench" / "SKILL.md"
LEADERBOARD = ROOT / "results" / "leaderboard.json"


def _load_integration():
    spec = importlib.util.spec_from_file_location("gvb_leaderboard_manifest", MANIFEST_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _leaderboard():
    return json.loads(LEADERBOARD.read_text(encoding="utf-8"))


def _manifest():
    mod = _load_integration()
    return mod, mod.manifest_from_leaderboard(_leaderboard())


def _known_digits(manifest):
    digits = set()
    for entry in manifest.values():
        value = entry["value"]
        for places in (1, 2, 3, 4):
            digits.add(format(value, f".{places}f"))
            digits.add(format(value * 100.0, f".{places}f"))
    return digits


def _allowed_tokens():
    allowed = set()
    for line in ALLOWLIST.read_text(encoding="utf-8").splitlines():
        body = line.split("#", 1)[0].strip()
        if body:
            allowed.add(body)
    return allowed


def _unexplained_decimals(text, manifest):
    known = _known_digits(manifest) | _allowed_tokens()
    return [m.group(1) for m in DECIMAL.finditer(text) if m.group(1) not in known]


def _tamper(text, manifest):
    token = next(m.group(1) for m in DECIMAL.finditer(text))
    known = _known_digits(manifest) | _allowed_tokens()
    replacement = next(c for c in ("9.999", "8.888", "7.777", "6.666") if c not in known)
    return text.replace(token, replacement, 1), replacement


def test_manifest_matches_every_numeric_leaderboard_field():
    mod, manifest = _manifest()
    lb = _leaderboard()
    expected_slots = 0
    if "total_results" in lb:
        expected_slots += 1
        assert manifest["benchmark.total_results"]["value"] == float(lb["total_results"])
    for row in lb["models"]:
        prefix = "leaderboard." + mod._slug(row["model"])
        numeric_fields = [k for k, v in row.items()
                          if k not in {"task_stats"} and isinstance(v, (int, float)) and not isinstance(v, bool)]
        expected_slots += len(numeric_fields) + len(row.get("tracks", {})) + (2 if "overall_ci95" in row else 0)
        for field in numeric_fields:
            assert manifest[f"{prefix}.{field}"]["value"] == pytest.approx(float(row[field]))
        for track, value in row.get("tracks", {}).items():
            slot = f"{prefix}.track_{mod._slug(track)}"
            assert manifest[slot]["value"] == pytest.approx(float(value))
            assert manifest[slot]["source"].endswith(f".tracks.{track}")
        if "overall_ci95" in row:
            assert manifest[f"{prefix}.overall_ci95_low"]["value"] == pytest.approx(row["overall_ci95"][0])
            assert manifest[f"{prefix}.overall_ci95_high"]["value"] == pytest.approx(row["overall_ci95"][1])
    assert len(manifest) == expected_slots
    assert not any("task_stats" in name or "model" == name for name in manifest)


def test_manifest_cli_writes_same_json(tmp_path, monkeypatch, capsys):
    mod = _load_integration()
    out = tmp_path / "manifest.json"
    monkeypatch.chdir(ROOT)
    assert mod.main(["--leaderboard", "results/leaderboard.json", "--out", str(out)]) == 0
    assert str(out) in capsys.readouterr().out
    assert out.read_text(encoding="utf-8") == mod.manifest_json(mod.manifest_from_leaderboard(_leaderboard()))


def test_manifest_rejects_malformed_leaderboard():
    mod = _load_integration()
    with pytest.raises(ValueError):
        mod.manifest_from_leaderboard({"models": []})
    with pytest.raises(ValueError):
        mod.manifest_from_leaderboard({"models": [{"overall": 1.0}]})
    with pytest.raises(ValueError):
        mod.manifest_from_leaderboard({"models": [{"model": "m", "tracks": []}]})
    with pytest.raises(ValueError):
        mod.manifest_from_leaderboard({"models": [{"model": "m", "overall_ci95": [0.1]}]})


def test_brief_decimals_are_traceable_and_tamper_detected():
    _, manifest = _manifest()
    brief = BRIEF.read_text(encoding="utf-8")
    assert _unexplained_decimals(brief, manifest) == []
    tampered, replacement = _tamper(brief, manifest)
    assert tampered != brief
    assert _unexplained_decimals(tampered, manifest) == [replacement]


def test_skill_frontmatter_and_required_guidance():
    text = SKILL.read_text(encoding="utf-8")
    assert text.startswith("---\nname: geoveribench\ndescription:")
    for tool in ("list_tasks", "get_task", "grade_answer", "leaderboard"):
        assert tool in text
    assert "expected" in text and "debug" in text and "oracle" in text
    assert "claimforge" in text
    assert "provenance, not truth" in text


@pytest.mark.skipif(not CLAIMFORGE, reason="set CLAIMFORGE_CLI or install claimforge for live audit tests")
def test_claimforge_audit_accepts_brief(tmp_path):
    mod, manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(mod.manifest_json(manifest), encoding="utf-8")
    brief = BRIEF.read_text(encoding="utf-8")
    proc = subprocess.run(
        [CLAIMFORGE, "audit", str(BRIEF), "-m", str(manifest_path), "--allowlist", str(ALLOWLIST)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    record = json.loads(proc.stdout)
    assert record["verdict"] == "PASS"
    assert record["numbers"]["unexplained"] == 0
    assert record["numbers"]["checked"] == len(DECIMAL.findall(brief))


@pytest.mark.skipif(not CLAIMFORGE, reason="set CLAIMFORGE_CLI or install claimforge for live audit tests")
def test_claimforge_audit_rejects_tampered_decimal(tmp_path):
    mod, manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(mod.manifest_json(manifest), encoding="utf-8")
    brief = BRIEF.read_text(encoding="utf-8")
    tampered, replacement = _tamper(brief, manifest)
    tampered_path = tmp_path / "brief_tampered.md"
    tampered_path.write_text(tampered, encoding="utf-8")
    proc = subprocess.run(
        [CLAIMFORGE, "audit", str(tampered_path), "-m", str(manifest_path), "--allowlist", str(ALLOWLIST)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 1, proc.stderr
    record = json.loads(proc.stdout)
    assert record["verdict"] == "REJECT"
    assert record["numbers"]["unexplained"] == 1
    assert any(issue["rule"] == "unexplained_number" and replacement in issue["detail"]
               for issue in record["issues"])
