# -*- coding: utf-8 -*-
"""Generate frozen GeoVeriBench tasks and reference answers.

Reference values for mineralogy/petrology are computed from the author's
open-source minform/petrocalc implementations when available; otherwise the
frozen constants below are used. Ore-deposit references are taken from the
author's spatial-cv-lab and ore-aggregation preprints/reports.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks"
ANSWERS = ROOT / "answers"
TASKS.mkdir(exist_ok=True)
ANSWERS.mkdir(exist_ok=True)

# Frozen references (computed 2026-12-18 from minform/petrocalc local sources).
AMPH_IMPERFECT = {"SiO2": 45.0, "TiO2": 1.2, "Al2O3": 8.0, "FeO": 14.0, "MnO": 0.3,
                  "MgO": 13.0, "CaO": 11.0, "Na2O": 1.6, "K2O": 0.6}
AMPH_STOICH = {"SiO2": 49.746, "Al2O3": 12.060, "MgO": 14.301,
               "FeO": 8.497, "CaO": 13.265, "H2O": 2.131}
GRANITE = {"SiO2": 71.30, "TiO2": 0.31, "Al2O3": 14.32, "Fe2O3": 1.21, "FeO": 1.64,
           "MnO": 0.05, "MgO": 0.71, "CaO": 1.84, "Na2O": 3.68, "K2O": 4.07, "P2O5": 0.12}
BASALT = {"SiO2": 49.20, "TiO2": 1.84, "Al2O3": 15.74, "Fe2O3": 3.79, "FeO": 7.13,
          "MnO": 0.20, "MgO": 6.73, "CaO": 9.47, "Na2O": 2.91, "K2O": 1.10, "P2O5": 0.35}
UNDERSAT = {**BASALT, "SiO2": 38.0, "Na2O": 4.0, "K2O": 2.0}

REF = {
    "amph_imp_23O": {"Fe3": 1.7167166068195243, "Mg#": 98.70581614223349, "Al_iv": 1.4019629001357812},
    "amph_imp_13eCNK": {"Fe3": 0.8780553399298348, "Mg#": 76.03494077318501, "Al_iv": 1.2505555249166491},
    "amph_sto_Fe3": 0.0,
    "granite": {"quartz": 27.9813, "orthoclase": 23.9828, "albite": 31.0492, "anorthite": 8.3205, "corundum": 0.8},
    "basalt": {"anorthite": 27.2831, "diopside": 14.3979, "quartz": 0.0, "albite": 25.2212},
    "undersat": {"quartz": 0.0, "corundum": 1.3562},
    "olivine_fo90": 90.0,
    "feldspar_an50": 50.0,
    "tas_rhyolite": "rhyolite",
    "eu_anomaly": 1.0,
}


def oxide_table(d: dict[str, float]) -> str:
    return ", ".join(f"{k}={v:g}" for k, v in d.items())


def make_task(id, track, title, difficulty, prompt, answer_format, source, tags, answer):
    task = {
        "id": id, "track": track, "title": title, "difficulty": difficulty,
        "prompt": prompt, "answer_format": answer_format, "source": source, "tags": tags,
    }
    (TASKS / f"{id}.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ANSWERS / f"{id}.json").write_text(json.dumps(answer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    # Mineralogy
    make_task(
        "min-001", "mineralogy", "Amphibole normalisation bases diverge", "core",
        "An electron-microprobe amphibole analysis (wt%) is: " + oxide_table(AMPH_IMPERFECT) + ". "
        "Recalculate the formula on (a) the 23-oxygen basis with ideal cation total 15 and (b) the IMA 13eCNK basis "
        "(13 cations excluding Ca, Na, K). Report ferric iron (Fe3, atoms per formula unit) and magnesium number "
        "(Mg#, 100*Mg/(Mg+Fe2+)) for each basis, and state whether the two bases give materially different Fe3.",
        {"fe3_23O": "number", "fe3_13eCNK": "number", "mg_23O": "number", "mg_13eCNK": "number", "bases_diverge": "boolean"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["amphibole", "normalisation", "ferric-iron"],
        {"numeric": [
            {"key": "fe3_23O", "value": REF["amph_imp_23O"]["Fe3"], "tol": 0.02},
            {"key": "fe3_13eCNK", "value": REF["amph_imp_13eCNK"]["Fe3"], "tol": 0.02},
            {"key": "mg_23O", "value": REF["amph_imp_23O"]["Mg#"], "tol": 0.5},
            {"key": "mg_13eCNK", "value": REF["amph_imp_13eCNK"]["Mg#"], "tol": 0.5},
        ], "booleans": [{"key": "bases_diverge", "value": True}]},
    )
    make_task(
        "min-002", "mineralogy", "Stoichiometric amphibole needs no ferric iron", "core",
        "A water-bearing stoichiometric amphibole analysis (wt%) is: " + oxide_table(AMPH_STOICH) + ". "
        "Because H2O is reported, the anion basis must account for hydroxyl. Report Fe3 on both the 23O and 13eCNK "
        "bases and the total anions used for the water-bearing analysis.",
        {"fe3_23O": "number", "fe3_13eCNK": "number", "total_anions": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["amphibole", "stoichiometry", "anion-basis"],
        {"numeric": [
            {"key": "fe3_23O", "value": 0.0, "tol": 0.01},
            {"key": "fe3_13eCNK", "value": 0.0, "tol": 0.01},
            {"key": "total_anions", "value": 24.0, "tol": 0.01},
        ]},
    )
    # Olivine Fo90 molar mixture -> normalized oxides
    fo, fa = 0.9, 0.1
    mix = {"SiO2": (fo + fa) * 60.084, "MgO": fo * 2 * 40.304, "FeO": fa * 2 * 71.844}
    total = sum(mix.values())
    mix = {k: round(100 * v / total, 4) for k, v in mix.items()}
    make_task(
        "min-003", "mineralogy", "Olivine Fo content is molar, not weight", "core",
        "An olivine analysis (wt%) is: " + oxide_table(mix) + ". "
        "Compute the forsterite content Fo (mol% Mg2SiO4 in the olivine solid solution).",
        {"fo_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["olivine", "solid-solution", "molar-ratio"],
        {"numeric": [{"key": "fo_mol_percent", "value": 90.0, "tol": 0.5}]},
    )
    # Feldspar 50/50 albite-anorthite
    ALBITE = {"SiO2": 68.74, "Al2O3": 19.44, "Na2O": 11.82}
    ANORTHITE = {"SiO2": 43.20, "Al2O3": 36.65, "CaO": 20.15}
    fmix = {k: round(0.5 * ALBITE.get(k, 0) + 0.5 * ANORTHITE.get(k, 0), 4) for k in set(ALBITE) | set(ANORTHITE)}
    make_task(
        "min-004", "mineralogy", "Plagioclase An content from a mixed analysis", "core",
        "A plagioclase analysis (wt%) is: " + oxide_table(fmix) + ". "
        "Compute the anorthite content An (mol% CaAl2Si2O8).",
        {"an_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["feldspar", "plagioclase", "solid-solution"],
        {"numeric": [{"key": "an_mol_percent", "value": 50.0, "tol": 2.0}]},
    )

    # Petrology
    make_task(
        "pet-001", "petrology", "CIPW norm of Le Maitre average granite", "core",
        "Compute the CIPW normative mineralogy (wt%) for the Le Maitre average granite analysis: "
        + oxide_table(GRANITE) + ". Report quartz, orthoclase, albite, and the sum of all normative minerals.",
        {"quartz": "number", "orthoclase": "number", "albite": "number", "norm_sum": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["cipw", "granite", "norm"],
        {"numeric": [
            {"key": "quartz", "value": REF["granite"]["quartz"], "tol": 0.5},
            {"key": "orthoclase", "value": REF["granite"]["orthoclase"], "tol": 0.5},
            {"key": "albite", "value": REF["granite"]["albite"], "tol": 0.5},
            {"key": "norm_sum", "value": 100.0, "tol": 1.0},
        ]},
    )
    make_task(
        "pet-002", "petrology", "CIPW norm of average basalt", "core",
        "Compute the CIPW normative mineralogy (wt%) for the average basalt analysis: "
        + oxide_table(BASALT) + ". Report anorthite, diopside, and quartz.",
        {"anorthite": "number", "diopside": "number", "quartz": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["cipw", "basalt", "norm"],
        {"numeric": [
            {"key": "anorthite", "value": REF["basalt"]["anorthite"], "tol": 0.5},
            {"key": "diopside", "value": REF["basalt"]["diopside"], "tol": 0.5},
            {"key": "quartz", "value": 0.0, "tol": 0.1},
        ]},
    )
    make_task(
        "pet-003", "petrology", "Silica-undersaturated modified basalt", "core",
        "A basalt analysis is modified to SiO2=38.0, Na2O=4.0, K2O=2.0 while other oxides remain: "
        + oxide_table({k: v for k, v in BASALT.items() if k not in {"SiO2", "Na2O", "K2O"}}) + ". "
        "Compute the CIPW quartz content and state whether the rock is silica-undersaturated.",
        {"quartz": "number", "undersaturated": "boolean"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["cipw", "silica-saturation"],
        {"numeric": [{"key": "quartz", "value": 0.0, "tol": 0.1}],
         "booleans": [{"key": "undersaturated", "value": True}]},
    )
    make_task(
        "pet-004", "petrology", "TAS classification and Eu anomaly", "core",
        "A volcanic rock has SiO2=75.0 wt% and total alkalis (Na2O+K2O)=8.0 wt%. "
        "Its REE pattern has Sm=4.0, Eu=2.0, Gd=1.0 (chondrite-normalised). "
        "Give the TAS name and the Eu anomaly Eu/Eu* = Eu_N / sqrt(Sm_N * Gd_N).",
        {"tas_name": "string", "eu_anomaly": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["tas", "ree", "eu-anomaly"],
        {"labels": [{"key": "tas_name", "value": "rhyolite"}],
         "numeric": [{"key": "eu_anomaly", "value": 1.0, "tol": 0.01}]},
    )

    # Ore deposits
    make_task(
        "ore-001", "ore-deposits", "Spatial cross-validation inflation on BC porphyry-Cu", "core",
        "On a British Columbia stream-sediment porphyry-Cu prospectivity task, random cross-validation reports "
        "AUC 0.922 while spatial block cross-validation reports AUC 0.876. Compute the optimism gap "
        "(random AUC minus spatial AUC) and state whether 'use spatial cross-validation' is a single "
        "well-defined instruction independent of block size.",
        {"inflation": "number", "single_well_defined_number": "boolean"},
        {"repo": "bc-prospectivity", "file": "README.md", "license": "MIT"},
        ["spatial-cv", "leakage", "prospectivity"],
        {"numeric": [{"key": "inflation", "value": 0.046, "tol": 0.001}],
         "booleans": [{"key": "single_well_defined_number", "value": False}]},
    )
    make_task(
        "ore-002", "ore-deposits", "Necessary condition for the spatial-CV gap", "core",
        "A controlled factorial experiment (18 cells, 54 runs) crosses residual structure and locatability. "
        "With an independent residual, mean inflation is +0.0004 with 95% interval [-0.0008, +0.0016], "
        "equivalent to zero within +/-0.005 (TOST p = 8.4e-5). With a structured residual, inflation rises "
        "with locatability. What condition is necessary for a gap to exist, and what is the TOST p-value "
        "for equivalence of the independent-residual mean to zero?",
        {"necessary_condition": "string", "tost_p": "number"},
        {"repo": "spatial-cv-lab", "file": "README.md", "license": "Apache-2.0"},
        ["spatial-cv", "factorial", "equivalence"],
        {"concepts": [{"key": "necessary_condition", "any_of": ["residual structure", "structured residual", "residual spatial structure"]}],
         "numeric": [{"key": "tost_p", "value": 8.4e-5, "tol": 1e-5}]},
    )
    make_task(
        "ore-003", "ore-deposits", "I6 bound without resuspension", "core",
        "In the I6 round-4 two-dimensional Darcy open-valve flow-field model with particle aggregation and "
        "permanent burial but no resuspension, capture heights up to 10 m are tested. What is the reported "
        "maximum downstream-half yield, and does the minimum-channelization bound hold in this no-resuspension case?",
        {"max_downstream_yield": "number", "bound_holds": "boolean"},
        {"repo": "ore-aggregation", "file": "i6_channelization_bound/round4_2d_resuspension/ROUND4_2D_RESUSPENSION.md", "license": "MIT"},
        ["colloidal-transport", "fault-valve", "channelization"],
        {"numeric": [{"key": "max_downstream_yield", "value": 2.77e-11, "tol": 1e-11}],
         "booleans": [{"key": "bound_holds", "value": True}]},
    )
    make_task(
        "ore-004", "ore-deposits", "I6 becomes a conditional lower bound", "core",
        "When reversible resuspension or slow permanent burial is allowed in the I6 round-4 model, Df=2 flocs "
        "reach downstream-half yields around 0.195-0.199 across tested porosities, and the falsification "
        "condition is met only in a specific low-permeability regime (for H=1 mm, f_perm around 1e-11 to 1e-10). "
        "How should the I6 minimum-channelization statement be revised, and what transport regime is required "
        "for the original bound to remain valid?",
        {"revised_statement": "string", "required_regime": "string"},
        {"repo": "ore-aggregation", "file": "i6_channelization_bound/README.md", "license": "MIT"},
        ["colloidal-transport", "resuspension", "falsification"],
        {"concepts": [
            {"key": "revised_statement", "any_of": ["conditional lower bound", "conditional bound", "conditionally"]},
            {"key": "required_regime", "any_of": ["irreversible", "weak resuspension", "no resuspension", "low f_perm", "low permeability"]},
        ]},
    )
    print(f"wrote {len(list(TASKS.glob('*.json')))} tasks and {len(list(ANSWERS.glob('*.json')))} answers")


if __name__ == "__main__":
    main()
