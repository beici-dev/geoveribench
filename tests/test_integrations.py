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


def test_manifest_matches_committed_leaderboard():
    _, manifest = _manifest()
    assert len(manifest) == 17
    assert manifest["benchmark.total_results"]["value"] == 24.0
    glm = "leaderboard.opencode_go_glm_5_3_high"
    deepseek = "leaderboard.opencode_go_deepseek_v4_1_flash_high"
    assert manifest[f"{glm}.overall"]["value"] == pytest.approx(0.618056)
    assert manifest[f"{glm}.mean_latency_s"]["value"] == pytest.approx(54.497)
    assert manifest[f"{glm}.track_petrology"]["value"] == pytest.approx(0.854167)
    assert manifest[f"{glm}.track_ore_deposits"]["value"] == pytest.approx(0.5)
    assert manifest[f"{glm}.errors"]["value"] == 4.0
    assert manifest[f"{deepseek}.overall"]["value"] == pytest.approx(0.416667)
    assert manifest[f"{deepseek}.mean_latency_s"]["value"] == pytest.approx(92.485)
    assert manifest[f"{deepseek}.track_mineralogy"]["value"] == pytest.approx(0.25)
    assert manifest[f"{glm}.track_ore_deposits"]["source"] == (
        "results/leaderboard.json:opencode-go/glm-5.3#high.tracks.ore-deposits"
    )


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


def test_brief_decimals_are_traceable_and_tamper_detected():
    _, manifest = _manifest()
    brief = BRIEF.read_text(encoding="utf-8")
    assert _unexplained_decimals(brief, manifest) == []
    tampered = brief.replace("0.618", "0.619", 1)
    assert tampered != brief
    assert _unexplained_decimals(tampered, manifest) == ["0.619"]


def test_skill_frontmatter_and_required_guidance():
    text = SKILL.read_text(encoding="utf-8")
    assert text.startswith("---\nname: geoveribench\ndescription:")
    for tool in ("list_tasks", "get_task", "grade_answer", "leaderboard"):
        assert tool in text
    assert "expected" in text and "oracle" in text
    assert "claimforge" in text
    assert "provenance, not truth" in text


@pytest.mark.skipif(not CLAIMFORGE, reason="set CLAIMFORGE_CLI or install claimforge for live audit tests")
def test_claimforge_audit_accepts_brief(tmp_path):
    mod, manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(mod.manifest_json(manifest), encoding="utf-8")
    proc = subprocess.run(
        [CLAIMFORGE, "audit", str(BRIEF), "-m", str(manifest_path), "--allowlist", str(ALLOWLIST)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    record = json.loads(proc.stdout)
    assert record["verdict"] == "PASS"
    assert record["numbers"]["unexplained"] == 0
    assert record["numbers"]["checked"] == 17


@pytest.mark.skipif(not CLAIMFORGE, reason="set CLAIMFORGE_CLI or install claimforge for live audit tests")
def test_claimforge_audit_rejects_tampered_decimal(tmp_path):
    mod, manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(mod.manifest_json(manifest), encoding="utf-8")
    tampered = tmp_path / "brief_tampered.md"
    tampered.write_text(BRIEF.read_text(encoding="utf-8").replace("0.618", "0.619", 1), encoding="utf-8")
    proc = subprocess.run(
        [CLAIMFORGE, "audit", str(tampered), "-m", str(manifest_path), "--allowlist", str(ALLOWLIST)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 1, proc.stderr
    record = json.loads(proc.stdout)
    assert record["verdict"] == "REJECT"
    assert record["numbers"]["unexplained"] == 1
    assert any(issue["rule"] == "unexplained_number" and "0.619" in issue["detail"]
               for issue in record["issues"])
