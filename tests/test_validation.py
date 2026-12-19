"""Run the independent reference-validation harness as part of the test suite."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_references.py"


def _load_validator():
    spec = importlib.util.spec_from_file_location("gvb_validate_references", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_independent_reference_validation_passes():
    report = _load_validator().run_validation()
    assert report["ok"] is True
    assert report["tasks"] == 27
    assert len(report["independent_tasks"]) >= 21
    assert len(report["independent_checks"]) >= 43
    assert all(c["passed"] for c in report["independent_checks"])
    assert report["structural_errors"] == []
    assert report["discrimination"]["reference_perfect"] == 27
    assert report["discrimination"]["mutations_tested"] >= 56
    assert report["discrimination"]["failures"] == []
    assert "ore-005" in report["independent_tasks"]
    assert "min-004" in report["independent_tasks"]
    assert "pet-001" in report["independent_tasks"]
    assert report["provenance_only_tasks"] == ["ore-002", "ore-003", "ore-004"]
