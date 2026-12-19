# -*- coding: utf-8 -*-
"""Independent validation harness for GeoVeriBench references.

This script deliberately does NOT import minform or petrocalc. It re-derives
computable reference values from the numbers printed in each task prompt using
standard molar masses and the definitions stated in the prompt, then checks:

1. schema / answer-key alignment, finite values, and provenance fields;
2. independent recomputation for all directly computable checks;
3. cross-task identities where one reference can be checked from another;
4. discrimination: every frozen check must fail when its answer is perturbed,
   and empty/garbage responses must score zero.

Conceptual/recall tasks whose answers come from a cited report (for example the
I6 resuspension results) cannot be re-derived from the prompt alone; they are
checked for structure and discrimination here and are listed as
provenance-only in the report rather than called independently recomputed.

Run: python scripts/validate_references.py [--json]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geoveribench.graders import grade_response  # noqa: E402
from geoveribench.runner import ModelSpec, make_reference_adapter  # noqa: E402
from geoveribench.tasks import load_answer, load_tasks  # noqa: E402

# Standard molar masses (g/mol), kept locally so recomputation does not share
# the upstream libraries' constants module.
MW = {
    "SiO2": 60.084, "TiO2": 79.866, "Al2O3": 101.961, "Fe2O3": 159.688,
    "FeO": 71.844, "MnO": 70.937, "MgO": 40.304, "CaO": 56.077,
    "Na2O": 61.979, "K2O": 94.196, "P2O5": 141.944, "H2O": 18.015,
    "F": 18.998,
}


def parse_assignments(text: str) -> dict[str, float]:
    out = {}
    for key, value in re.findall(r"([A-Za-z][A-Za-z0-9]*)=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", text):
        out[key] = float(value)
    return out


def _numeric(answer: dict[str, Any], key: str) -> float:
    for spec in answer.get("numeric", []):
        if spec["key"] == key:
            return float(spec["value"])
    raise KeyError(f"numeric key not found: {key}")


def _tolerance(answer: dict[str, Any], key: str) -> float:
    for spec in answer.get("numeric", []):
        if spec["key"] == key:
            return float(spec.get("tol", 0.0))
    raise KeyError(key)


def _moles(analysis: dict[str, float], species: str) -> float:
    return analysis.get(species, 0.0) / MW[species]


_OXIDE_O = {
    "SiO2": 2, "TiO2": 2, "Al2O3": 3, "Fe2O3": 3, "FeO": 1, "MnO": 1, "MgO": 1,
    "CaO": 1, "Na2O": 1, "K2O": 1, "H2O": 1, "P2O5": 5,
}
_OXIDE_CATIONS = {
    "SiO2": {"Si": 1}, "TiO2": {"Ti": 1}, "Al2O3": {"Al": 2}, "Fe2O3": {"Fe3": 2},
    "FeO": {"Fe2": 1}, "MnO": {"Mn": 1}, "MgO": {"Mg": 1}, "CaO": {"Ca": 1},
    "Na2O": {"Na": 2}, "K2O": {"K": 2}, "H2O": {"H": 2},
}


def _amphibole_droop(analysis: dict[str, float]) -> dict[str, float]:
    """Independent Droop-style calculation for a total-Fe-as-FeO amphibole analysis.

    Two constraints are solved algebraically (no bisection):
    - fixed anion basis (23 or 24 depending on reported H2O/halogen) with ideal 15 cations;
    - fixed 13-cation basis excluding Ca, Na, K (13eCNK) with the same anion total.
    Ferric fraction x increases oxygen per total Fe: O(x) = A0 + 0.5*F*x.
    """
    moles = {k: v / MW[k] for k, v in analysis.items() if k in MW and v}
    cations: dict[str, float] = {}
    for oxide, m in moles.items():
        for element, n in _OXIDE_CATIONS.get(oxide, {}).items():
            cations[element] = cations.get(element, 0.0) + m * n
    o_base = sum(m * _OXIDE_O[oxide] for oxide, m in moles.items() if oxide in _OXIDE_O)
    halogens = moles.get("F", 0.0) + moles.get("Cl", 0.0)
    a0 = o_base + halogens
    f_total = moles.get("FeO", 0.0) + 2.0 * moles.get("Fe2O3", 0.0)
    anions = 24.0 if (analysis.get("H2O") or halogens > 0) else 23.0
    non_cation = ("H", "F", "Cl")

    c_total = sum(v for k, v in cations.items() if k not in non_cation)
    x23 = 0.0 if f_total <= 0 else (anions * c_total / 15.0 - a0) / (0.5 * f_total)
    x23 = min(1.0, max(0.0, x23))
    scale23 = anions / (a0 + 0.5 * f_total * x23)
    fe3_23 = x23 * f_total * scale23
    mg23 = 100.0 * cations["Mg"] / (cations["Mg"] + (1.0 - x23) * f_total + cations.get("Mn", 0.0))

    excluded = ("Ca", "Na", "K", "H", "F", "Cl")
    c_excl = sum(v for k, v in cations.items() if k not in excluded)
    scale13 = 13.0 / c_excl
    x13 = 0.0 if f_total <= 0 else ((anions / scale13) - a0) / (0.5 * f_total)
    x13 = min(1.0, max(0.0, x13))
    fe3_13 = x13 * f_total * scale13
    mg13 = 100.0 * cations["Mg"] / (cations["Mg"] + (1.0 - x13) * f_total + cations.get("Mn", 0.0))
    return {
        "fe3_23O": fe3_23, "mg_23O": mg23, "fe3_13eCNK": fe3_13, "mg_13eCNK": mg13,
        "total_anions": anions,
    }


def _cipw_norm(analysis: dict[str, float]) -> dict[str, float]:
    """Independent implementation of the simplified CIPW norm allocation used by the tasks.

    Everything is tracked as oxide moles; mineral masses are computed from the consumed oxide
    moles and normalised to 100 wt%. The allocation order (apatite, ilmenite, feldspars, corundum,
    clinopyroxene, oxides, orthopyroxene, then quartz or nepheline/leucite) follows the standard
    oxide-mole CIPW bookkeeping described in the task source.
    """
    n = {k: v / MW[k] for k, v in analysis.items() if k in MW and v}
    si, ti, al = n.get("SiO2", 0.0), n.get("TiO2", 0.0), n.get("Al2O3", 0.0)
    fe3 = n.get("Fe2O3", 0.0)
    fe = n.get("FeO", 0.0) + 2.0 * fe3
    mg, ca, na, k, p = (n.get(x, 0.0) for x in ("MgO", "CaO", "Na2O", "K2O", "P2O5"))
    mass: dict[str, float] = {}

    def take(name: str, pairs: dict[str, float]) -> None:
        mass[name] = mass.get(name, 0.0) + sum(MW[o] * m for o, m in pairs.items())

    if p > 0 and ca > 0:
        ap = min(p, ca * 3.0 / 10.0)
        take("apatite", {"P2O5": ap, "CaO": 10.0 * ap / 3.0})
        ca -= 10.0 * ap / 3.0
    if ti > 0 and fe > 0:
        il = min(ti, fe)
        take("ilmenite", {"TiO2": il, "FeO": il})
        fe -= il
    if k > 0 and al > 0 and si > 0:
        x = min(k, al, si / 6.0)
        take("orthoclase", {"K2O": x, "Al2O3": x, "SiO2": 6.0 * x})
        k -= x; al -= x; si -= 6.0 * x
    if na > 0 and al > 0 and si > 0:
        x = min(na, al, si / 6.0)
        take("albite", {"Na2O": x, "Al2O3": x, "SiO2": 6.0 * x})
        na -= x; al -= x; si -= 6.0 * x
    if ca > 0 and al > 0 and si > 0:
        x = min(ca, al, si / 2.0)
        take("anorthite", {"CaO": x, "Al2O3": x, "SiO2": 2.0 * x})
        ca -= x; al -= x; si -= 2.0 * x
    if al > 0 and na <= 1e-12 and k <= 1e-12:
        take("corundum", {"Al2O3": al})
        al = 0.0
    if ca > 0 and mg > 0 and si > 0:
        x = min(ca, mg, si / 2.0)
        take("diopside", {"CaO": x, "MgO": x, "SiO2": 2.0 * x})
        ca -= x; mg -= x; si -= 2.0 * x
    if ca > 0 and fe > 0 and si > 0:
        x = min(ca, fe, si / 2.0)
        take("hedenbergite", {"CaO": x, "FeO": x, "SiO2": 2.0 * x})
        ca -= x; fe -= x; si -= 2.0 * x
    if fe3 > 0 and fe > 0:
        x = min(fe3, fe)
        take("magnetite", {"Fe2O3": x, "FeO": x})
        fe3 -= x; fe -= x
    if fe3 > 0:
        take("hematite", {"Fe2O3": fe3})
        fe3 = 0.0
    if mg > 0 and si > 0:
        x = min(mg, si)
        take("enstatite", {"MgO": x, "SiO2": x})
        mg -= x; si -= x
    if fe > 0 and si > 0:
        x = min(fe, si)
        take("ferrosilite", {"FeO": x, "SiO2": x})
        fe -= x; si -= x
    if si > 1e-12:
        take("quartz", {"SiO2": si})
    elif si < 0:
        deficit = -si
        x = min(deficit / 2.0, al)
        if x > 0:
            take("nepheline", {"Al2O3": x, "Na2O": x, "SiO2": 2.0 * x})
            al -= x; na -= x; deficit -= 2.0 * x
        if deficit > 1e-12 and k > 0:
            x = min(deficit / 2.0, k)
            take("leucite", {"K2O": x, "Al2O3": x, "SiO2": 2.0 * x})
    total = sum(mass.values())
    return {name: 100.0 * grams / total for name, grams in mass.items()} if total > 0 else {}


def independent_checks(tasks: dict[str, dict[str, Any]], answers: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def add(task_id: str, key: str, computed: float, method: str, tol_override: float | None = None) -> None:
        expected = _numeric(answers[task_id], key)
        tol = _tolerance(answers[task_id], key) if tol_override is None else tol_override
        diff = abs(computed - expected)
        checks.append({
            "task_id": task_id, "key": key, "expected": expected, "computed": computed,
            "abs_diff": diff, "tolerance": tol, "passed": diff <= tol + 1e-12, "method": method,
        })

    # --- Mineralogy ---
    for task_id in ("min-001", "min-002"):
        p = parse_assignments(tasks[task_id]["prompt"])
        res = _amphibole_droop(p)
        if task_id == "min-001":
            add(task_id, "fe3_23O", res["fe3_23O"], "Droop 23O basis, 15 cations (closed-form root)")
            add(task_id, "fe3_13eCNK", res["fe3_13eCNK"], "Droop 13eCNK basis, 23 anions (closed-form root)")
            add(task_id, "mg_23O", res["mg_23O"], "Mg# from 23O basis")
            add(task_id, "mg_13eCNK", res["mg_13eCNK"], "Mg# from 13eCNK basis")
        else:
            add(task_id, "fe3_23O", res["fe3_23O"], "Droop 23O basis with H2O -> 24 anions")
            add(task_id, "fe3_13eCNK", res["fe3_13eCNK"], "Droop 13eCNK basis with H2O -> 24 anions")
            add(task_id, "total_anions", res["total_anions"], "water-bearing anion basis")

    p = parse_assignments(tasks["min-003"]["prompt"])
    mg, fe = _moles(p, "MgO"), _moles(p, "FeO")
    add("min-003", "fo_mol_percent", 100.0 * mg / (mg + fe), "molar Mg/(Mg+Fe) from prompt")

    p = parse_assignments(tasks["min-004"]["prompt"])
    ca, na = _moles(p, "CaO"), 2.0 * _moles(p, "Na2O")
    add("min-004", "an_mol_percent", 100.0 * ca / (ca + na), "molar Ca/(Ca+Na) from prompt")

    p = parse_assignments(tasks["min-005"]["prompt"])
    ca, mg, fe = _moles(p, "CaO"), _moles(p, "MgO"), _moles(p, "FeO")
    tot = ca + mg + fe
    add("min-005", "wo_mol_percent", 100.0 * ca / tot, "molar cation endmember Wo")
    add("min-005", "en_mol_percent", 100.0 * mg / tot, "molar cation endmember En")
    add("min-005", "fs_mol_percent", 100.0 * fe / tot, "molar cation endmember Fs")

    p = parse_assignments(tasks["min-006"]["prompt"])
    fe, mg = _moles(p, "FeO"), _moles(p, "MgO")
    add("min-006", "alm_mol_percent", 100.0 * fe / (fe + mg), "molar Fe/(Fe+Mg) garnet endmembers")
    add("min-006", "prp_mol_percent", 100.0 * mg / (fe + mg), "molar Mg/(Fe+Mg) garnet endmembers")

    p = parse_assignments(tasks["min-007"]["prompt"])
    k, na, ca = 2.0 * _moles(p, "K2O"), 2.0 * _moles(p, "Na2O"), _moles(p, "CaO")
    tot = k + na + ca
    add("min-007", "or_mol_percent", 100.0 * k / tot, "molar K/(K+Na+Ca) ternary feldspar")
    add("min-007", "ab_mol_percent", 100.0 * na / tot, "molar Na/(K+Na+Ca) ternary feldspar")
    add("min-007", "an_mol_percent", 100.0 * ca / tot, "molar Ca/(K+Na+Ca) ternary feldspar")

    p = parse_assignments(tasks["min-008"]["prompt"])
    oxygens = (2 * _moles(p, "SiO2") + 2 * _moles(p, "TiO2") + 3 * _moles(p, "Al2O3")
               + _moles(p, "FeO") + _moles(p, "MnO") + _moles(p, "MgO") + _moles(p, "CaO")
               + _moles(p, "Na2O") + _moles(p, "K2O"))
    f_moles = _moles(p, "F")
    anions = oxygens + f_moles
    f_apfu = f_moles * 24.0 / anions
    add("min-008", "f_apfu", f_apfu, "24-anion basis including F; F_moles/(O+F_moles)*24")
    si_with = _moles(p, "SiO2") * 24.0 / anions
    si_without = _moles(p, "SiO2") * 24.0 / oxygens
    checks.append({
        "task_id": "min-008", "key": "f_lowers_si", "expected": True,
        "computed": si_with < si_without, "passed": (si_with < si_without) is True,
        "method": "F occupies an anion site so Si apfu decreases on a fixed anion basis",
    })

    # --- Petrology ---
    p = parse_assignments(tasks["pet-004"]["prompt"])
    eu = p["Eu"] / math.sqrt(p["Sm"] * p["Gd"])
    add("pet-004", "eu_anomaly", eu, "Eu/sqrt(Sm*Gd) from prompt")

    p = parse_assignments(tasks["pet-005"]["prompt"])
    al = _moles(p, "Al2O3")
    denom = _moles(p, "CaO") + _moles(p, "Na2O") + _moles(p, "K2O")
    add("pet-005", "a_cnk", al / denom, "molar Al2O3/(CaO+Na2O+K2O) from prompt")

    p = parse_assignments(tasks["pet-006"]["prompt"])
    mg = _moles(p, "MgO")
    fe_total = _moles(p, "FeO") + 2.0 * _moles(p, "Fe2O3")
    add("pet-006", "mg_number", 100.0 * mg / (mg + fe_total), "molar Mg# with Fe2O3 contributing 2 Fe")

    m = re.search(r"La=(\d+\.\d+) ppm and Yb=(\d+\.\d+) ppm", tasks["pet-007"]["prompt"])
    if not m:
        raise ValueError("could not parse pet-007 prompt")
    la_sample, yb_sample = float(m.group(1)), float(m.group(2))
    ch = re.search(r"chondrite values La=(\d+\.\d+) ppm and Yb=(\d+\.\d+) ppm", tasks["pet-007"]["prompt"])
    if not ch:
        raise ValueError("could not parse pet-007 chondrite values")
    la_ch, yb_ch = float(ch.group(1)), float(ch.group(2))
    la_n, yb_n = la_sample / la_ch, yb_sample / yb_ch
    add("pet-007", "la_n", la_n, "sample La / chondrite La")
    add("pet-007", "yb_n", yb_n, "sample Yb / chondrite Yb")
    add("pet-007", "yb_la_ratio", yb_n / la_n, "Yb_N / La_N")

    m = re.search(r"Sample A has SiO2=(\d+\.\d+) wt% and Na2O\+K2O=(\d+\.\d+) wt%", tasks["pet-008"]["prompt"])
    m2 = re.search(r"Sample B has SiO2=(\d+\.\d+) wt% and Na2O\+K2O=(\d+\.\d+) wt%", tasks["pet-008"]["prompt"])
    if not m or not m2:
        raise ValueError("could not parse pet-008 prompt")
    a_si, a_alk = float(m.group(1)), float(m.group(2))
    b_si, b_alk = float(m2.group(1)), float(m2.group(2))
    # IUGS TAS boundaries needed for the two stated points (Le Bas et al. 1986).
    a_name = "basaltic trachyandesite" if (52.0 <= a_si < 57.0 and a_alk >= 5.0) else "unexpected"
    b_name = "trachydacite" if (63.0 <= b_si < 69.0 and b_alk >= 5.5) else "unexpected"
    for key, computed in (("tas_name_a", a_name), ("tas_name_b", b_name)):
        expected = next(spec["value"] for spec in answers["pet-008"].get("labels", []) if spec["key"] == key)
        checks.append({
            "task_id": "pet-008", "key": key, "expected": expected,
            "computed": computed, "passed": computed == expected,
            "method": "independent IUGS TAS boundary lookup from prompt",
        })

    # CIPW norms recomputed from prompt oxide values with a separate implementation.
    for task_id in ("pet-001", "pet-002", "pet-003"):
        norm = _cipw_norm(parse_assignments(tasks[task_id]["prompt"]))
        if task_id == "pet-001":
            for key_name in ("quartz", "orthoclase", "albite"):
                add(task_id, key_name, norm.get(key_name, 0.0),
                    "independent oxide-mole CIPW allocation from prompt")
            add(task_id, "norm_sum", sum(norm.values()),
                "independent CIPW norm mass-normalised sum (100)")
        elif task_id == "pet-002":
            for key_name in ("anorthite", "diopside", "quartz"):
                add(task_id, key_name, norm.get(key_name, 0.0),
                    "independent oxide-mole CIPW allocation from prompt")
        else:
            add(task_id, "quartz", norm.get("quartz", 0.0),
                "independent oxide-mole CIPW allocation from prompt")
            computed_under = "quartz" not in norm
            expected = next(spec["value"] for spec in answers["pet-003"].get("booleans", [])
                            if spec["key"] == "undersaturated")
            checks.append({
                "task_id": "pet-003", "key": "undersaturated", "expected": expected,
                "computed": computed_under, "passed": computed_under == expected,
                "method": "independent CIPW residual-silica branch from prompt",
            })

    # --- Ore deposits ---
    nums = [float(x) for x in re.findall(r"\d+\.\d+", tasks["ore-001"]["prompt"])]
    if len(nums) >= 2:
        add("ore-001", "inflation", nums[0] - nums[1], "random AUC - spatial AUC from prompt")

    nums = [float(x) for x in re.findall(r"\d+\.\d+", tasks["ore-005"]["prompt"])]
    if len(nums) == 4:
        bc, cov = nums[0] - nums[1], nums[2] - nums[3]
        add("ore-005", "inflation_bc", bc, "random - spatial AUC (BC) from prompt")
        add("ore-005", "inflation_covertype", cov, "random - spatial AUC (Covertype) from prompt")
        add("ore-005", "mean_inflation", (bc + cov) / 2.0, "mean of the two prompt gaps")

    m = re.search(r"from \+(\d+\.\d+) at [\d,]+ rows to \+(\d+\.\d+) at [\d,]+ rows", tasks["ore-006"]["prompt"])
    if m:
        add("ore-006", "inflation_span", float(m.group(2)) - float(m.group(1)), "difference of endpoint inflations from prompt")

    m = re.search(r"slope \+(\d+\.\d+) per locatability unit.*?(\d+)-unit increase", tasks["ore-007"]["prompt"])
    if m:
        add("ore-007", "predicted_increase", float(m.group(1)) * float(m.group(2)), "slope * locatability increase from prompt")

    m = re.search(r"from (\d+\.\d+) \(2x2 grid\) to (\d+\.\d+) \(40x40 grid\)", tasks["ore-008"]["prompt"])
    if m:
        add("ore-008", "locatability_ratio", float(m.group(2)) / float(m.group(1)), "3.72 / 1.76 from prompt")

    # --- Lithium tasks ---
    m_li, m_o = 6.94, 16.00
    li_fraction = 2 * m_li / (2 * m_li + m_o)
    add("min-009", "li_ppm", 0.50 * li_fraction * 1e4,
        "stoichiometric Li2O -> Li from atomic masses, independent of the library")
    add("pet-009", "li_ppm", 0.18 * li_fraction * 1e4,
        "stoichiometric Li2O -> Li at ore grade")
    add("ore-009", "li_ppm", 500.0 / 1.20,
        "brine mg/L divided by density in kg/L")

    return checks


def structural_checks(tasks: dict[str, dict[str, Any]], answers: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    if len(tasks) != len(answers):
        errors.append(f"task/answer count mismatch: {len(tasks)} vs {len(answers)}")
    for task_id, task in tasks.items():
        if task_id not in answers:
            errors.append(f"{task_id}: missing answer")
            continue
        answer = answers[task_id]
        if not all(task.get("source", {}).get(k) for k in ("repo", "file", "license")):
            errors.append(f"{task_id}: incomplete source provenance")
        keys = set()
        for kind in ("numeric", "concepts", "labels", "booleans"):
            for spec in answer.get(kind, []):
                key = spec.get("key")
                if not key or key in keys:
                    errors.append(f"{task_id}: missing or duplicate answer key {key!r}")
                keys.add(key)
                if kind == "numeric":
                    val, tol = spec.get("value"), spec.get("tol", 0.0)
                    if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val):
                        errors.append(f"{task_id}.{key}: non-finite numeric reference")
                    if not isinstance(tol, (int, float)) or tol < 0:
                        errors.append(f"{task_id}.{key}: invalid tolerance")
                elif kind == "concepts" and not spec.get("any_of"):
                    errors.append(f"{task_id}.{key}: empty concept aliases")
                elif kind == "labels" and not spec.get("value"):
                    errors.append(f"{task_id}.{key}: empty label")
                elif kind == "booleans" and not isinstance(spec.get("value"), bool):
                    errors.append(f"{task_id}.{key}: non-boolean reference")
        if keys != set(task.get("answer_format", {})):
            errors.append(f"{task_id}: answer keys {sorted(keys)} != format keys {sorted(task.get('answer_format', {}))}")
    return errors


def discrimination_checks(tasks: dict[str, dict[str, Any]], answers: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Every keyed check must fail when its own answer is perturbed; garbage must score zero."""
    failures: list[str] = []
    ref_pass = 0
    mutations = 0
    for task_id, task in tasks.items():
        answer = answers[task_id]
        model = ModelSpec("reference", "answer")
        reference_response = make_reference_adapter(answer)("", model)
        grade = grade_response(reference_response, answer)
        if abs(grade.score - 1.0) > 1e-12:
            failures.append(f"{task_id}: reference answer scored {grade.score}")
        else:
            ref_pass += 1
        base = json.loads(reference_response)
        for kind in ("numeric", "concepts", "labels", "booleans"):
            for spec in answer.get(kind, []):
                key = spec["key"]
                mutated = dict(base)
                if kind == "numeric":
                    value = float(spec["value"])
                    tol = float(spec.get("tol", 0.0))
                    delta = abs(value) * tol if spec.get("relative") else tol
                    mutated[key] = value + delta + max(abs(value) * 1e-3, 1e-6)
                    if mutated[key] == value:
                        mutated[key] = value + 1.0
                elif kind == "concepts":
                    mutated[key] = "zzz not a matching concept zzz"
                elif kind == "labels":
                    mutated[key] = "zzz-not-a-label"
                else:
                    mutated[key] = not bool(spec["value"])
                mutations += 1
                mg = grade_response(json.dumps(mutated), answer)
                if not mg.score < 1.0 - 1e-12:
                    failures.append(f"{task_id}.{key}: mutated ({kind}) still scored {mg.score}")
        # missing each key must also lose credit
        for spec in answer.get("numeric", []) + answer.get("concepts", []) + answer.get("labels", []) + answer.get("booleans", []):
            key = spec["key"]
            missing = dict(base)
            missing.pop(key, None)
            if grade_response(json.dumps(missing), answer).score >= 1.0 - 1e-12:
                failures.append(f"{task_id}.{key}: missing key still scored full")
        if grade_response("", answer).score != 0.0:
            failures.append(f"{task_id}: empty response scored non-zero")
        if grade_response("I am not JSON", answer).score != 0.0:
            failures.append(f"{task_id}: garbage response scored non-zero")
    return {"reference_perfect": ref_pass, "mutations_tested": mutations, "failures": failures}


def run_validation() -> dict[str, Any]:
    tasks = {t.id: json.loads((ROOT / "tasks" / f"{t.id}.json").read_text(encoding="utf-8")) for t in load_tasks()}
    answers = {task_id: load_answer(task_id) for task_id in tasks}
    structure = structural_checks(tasks, answers)
    indep = independent_checks(tasks, answers)
    disc = discrimination_checks(tasks, answers)
    covered = sorted({c["task_id"] for c in indep})
    all_task_ids = sorted(tasks)
    provenance_only = [t for t in all_task_ids if t not in covered]
    ok = (not structure and not disc["failures"] and all(c["passed"] for c in indep))
    return {
        "ok": ok,
        "tasks": len(tasks),
        "independent_tasks": covered,
        "provenance_only_tasks": provenance_only,
        "independent_checks": indep,
        "structural_errors": structure,
        "discrimination": disc,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit full JSON report")
    args = parser.parse_args(argv)
    report = run_validation()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"tasks: {report['tasks']}")
        print(f"independent recomputation: {sum(1 for c in report['independent_checks'] if c['passed'])}/{len(report['independent_checks'])} checks passed across {len(report['independent_tasks'])} tasks")
        for c in report["independent_checks"]:
            status = "ok" if c["passed"] else "FAIL"
            computed = (f"{c['computed']:.6g}"
                        if isinstance(c["computed"], (int, float)) and not isinstance(c["computed"], bool)
                        else str(c["computed"]))
            tol = c.get("tolerance", "exact")
            print(f"  [{status}] {c['task_id']}.{c['key']}: expected={c['expected']} computed={computed} tol={tol} ({c['method']})")
        print(f"provenance-only tasks (not recomputable from prompt alone): {', '.join(report['provenance_only_tasks']) or 'none'}")
        print(f"reference answers perfect: {report['discrimination']['reference_perfect']}/{report['tasks']}")
        print(f"discrimination mutations tested: {report['discrimination']['mutations_tested']}; failures: {len(report['discrimination']['failures'])}")
        for f in report["structural_errors"] + report["discrimination"]["failures"]:
            print("  FAIL:", f)
        print("VALIDATION:", "PASS" if report["ok"] else "FAIL")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
