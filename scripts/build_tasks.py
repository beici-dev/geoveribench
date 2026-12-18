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
    # 13eCNK Fe3/Mg# corrected in v0.2: the true oxygen-balance root is x=0.398912
    # (Fe3=0.700533, Mg#=72.6609); the v0.1 values 0.878055/76.0349 came from an inverted
    # bisection in the upstream minform ferric_from_oxygen helper, found by independent validation.
    "amph_imp_13eCNK": {"Fe3": 0.7005332172498531, "Mg#": 72.66085110443021, "Al_iv": 1.2505555249166491},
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
    fmix = {k: round(0.5 * ALBITE.get(k, 0) + 0.5 * ANORTHITE.get(k, 0), 4) for k in ("SiO2", "Al2O3", "Na2O", "CaO")}
    make_task(
        "min-004", "mineralogy", "Plagioclase An content from a mixed analysis", "core",
        "A plagioclase analysis (wt%) is: " + oxide_table(fmix) + ". "
        "Compute the anorthite content An (mol% CaAl2Si2O8).",
        {"an_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["feldspar", "plagioclase", "solid-solution"],
        {"numeric": [{"key": "an_mol_percent", "value": 48.508792, "tol": 1.0}]},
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
    # ------------------------------------------------------------------------------------------
    # v0.2 additions: 12 more tasks (4 per track). References are frozen from the same upstream
    # sources; scripts/validate_references.py re-derives the computable ones independently.
    # ------------------------------------------------------------------------------------------

    # Mineralogy: pyroxene Wo-En-Fs (ideal diopside analysis from minform round-trip tests)
    make_task(
        "min-005", "mineralogy", "Pyroxene Wo-En-Fs components from diopside", "core",
        "A diopside analysis (wt%) is: SiO2=55.49, MgO=18.61, CaO=25.90. Recalculate the pyroxene "
        "formula on a 6-oxygen, 4-cation basis and report wollastonite (Wo), enstatite (En), and "
        "ferrosilite (Fs) components in mol%.",
        {"wo_mol_percent": "number", "en_mol_percent": "number", "fs_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["pyroxene", "formula", "endmembers"],
        {"numeric": [
            {"key": "wo_mol_percent", "value": 50.0067, "tol": 0.5},
            {"key": "en_mol_percent", "value": 49.9933, "tol": 0.5},
            {"key": "fs_mol_percent", "value": 0.0, "tol": 0.5},
        ]},
    )
    # Garnet 60/40 molar almandine-pyrope mixture expressed as oxide wt%.
    make_task(
        "min-006", "mineralogy", "Garnet Alm-Prp from a 60/40 solid solution", "core",
        "A garnet analysis (wt%) is: SiO2=39.194, Al2O3=22.1704, MgO=10.5164, FeO=28.1192. "
        "Recalculate the formula on a 12-oxygen, 8-cation basis and report almandine (Alm) and "
        "pyrope (Prp) components in mol%.",
        {"alm_mol_percent": "number", "prp_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["garnet", "formula", "endmembers"],
        {"numeric": [
            {"key": "alm_mol_percent", "value": 60.0, "tol": 1.0},
            {"key": "prp_mol_percent", "value": 40.0, "tol": 1.0},
        ]},
    )
    # Ternary feldspar Or50 Ab30 An20 (molar) expressed as oxide wt%.
    make_task(
        "min-007", "mineralogy", "Ternary feldspar Or-Ab-An recast", "core",
        "A ternary feldspar analysis (wt%) is: K2O=8.6111, Al2O3=22.3702, SiO2=61.518, "
        "Na2O=3.3995, CaO=4.1011. Recalculate the formula on an 8-oxygen basis and report "
        "orthoclase (Or), albite (Ab), and anorthite (An) components in mol%.",
        {"or_mol_percent": "number", "ab_mol_percent": "number", "an_mol_percent": "number"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["feldspar", "ternary", "formula"],
        {"numeric": [
            {"key": "or_mol_percent", "value": 50.0, "tol": 1.5},
            {"key": "ab_mol_percent", "value": 30.0, "tol": 1.5},
            {"key": "an_mol_percent", "value": 20.0, "tol": 1.5},
        ]},
    )
    # Fluorine occupies an anion site; on a fixed anion basis it lowers framework Si apfu.
    make_task(
        "min-008", "mineralogy", "Fluorine occupies an amphibole anion site", "core",
        "An amphibole analysis (wt%) is: SiO2=45.0, TiO2=1.2, Al2O3=8.0, FeO=14.0, MnO=0.3, "
        "MgO=13.0, CaO=11.0, Na2O=1.6, K2O=0.6, plus F=1.5. Recalculate the formula on a "
        "24-anion basis in which F occupies an anion site together with O and OH. Report F atoms "
        "per formula unit (f_apfu) and state whether including F lowers the Si atoms per formula "
        "unit relative to the same analysis with F omitted on the same 24-anion basis.",
        {"f_apfu": "number", "f_lowers_si": "boolean"},
        {"repo": "minform", "file": "tests/test_minform.py", "license": "Apache-2.0"},
        ["amphibole", "halogen", "anion-basis"],
        {"numeric": [{"key": "f_apfu", "value": 0.730992, "tol": 0.02}],
         "booleans": [{"key": "f_lowers_si", "value": True}]},
    )

    # Petrology: standard calculations on the same average compositions.
    make_task(
        "pet-005", "petrology", "Aluminium saturation index of average granite", "core",
        "Using the Le Maitre average granite analysis SiO2=71.3, TiO2=0.31, Al2O3=14.32, "
        "Fe2O3=1.21, FeO=1.64, MnO=0.05, MgO=0.71, CaO=1.84, Na2O=3.68, K2O=4.07, P2O5=0.12, "
        "compute the aluminium saturation index A/CNK = mol Al2O3 / (mol CaO + mol Na2O + mol K2O) "
        "using molar oxide proportions, and state whether the rock is peraluminous (A/CNK > 1).",
        {"a_cnk": "number", "peraluminous": "boolean"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["acnk", "aluminium-saturation", "granite"],
        {"numeric": [{"key": "a_cnk", "value": 1.037306, "tol": 0.02}],
         "booleans": [{"key": "peraluminous", "value": True}]},
    )
    make_task(
        "pet-006", "petrology", "Molar Mg# of average basalt", "core",
        "Using the average basalt analysis SiO2=49.2, TiO2=1.84, Al2O3=15.74, Fe2O3=3.79, "
        "FeO=7.13, MnO=0.2, MgO=6.73, CaO=9.47, Na2O=2.91, K2O=1.1, P2O5=0.35, compute the "
        "magnesium number Mg# = 100 * Mg / (Mg + Fe_total) in molar proportions, taking all iron "
        "as Fe2+ (i.e. each mole of Fe2O3 contributes two moles of Fe2+).",
        {"mg_number": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["mg-number", "basalt", "molar"],
        {"numeric": [{"key": "mg_number", "value": 53.231, "tol": 0.5}]},
    )
    make_task(
        "pet-007", "petrology", "Rare-earth chondrite normalisation", "core",
        "A rock has La=0.474 ppm and Yb=0.340 ppm. Using McDonough & Sun (1995) chondrite "
        "values La=0.237 ppm and Yb=0.170 ppm, compute the chondrite-normalised values La_N "
        "and Yb_N, and the heavy-over-light ratio Yb_N / La_N.",
        {"la_n": "number", "yb_n": "number", "yb_la_ratio": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["ree", "chondrite", "normalisation"],
        {"numeric": [
            {"key": "la_n", "value": 2.0, "tol": 0.05},
            {"key": "yb_n", "value": 2.0, "tol": 0.05},
            {"key": "yb_la_ratio", "value": 1.0, "tol": 0.05},
        ]},
    )
    make_task(
        "pet-008", "petrology", "Normative corundum and differentiation index", "core",
        "Using the Le Maitre average granite analysis SiO2=71.3, TiO2=0.31, Al2O3=14.32, "
        "Fe2O3=1.21, FeO=1.64, MnO=0.05, MgO=0.71, CaO=1.84, Na2O=3.68, K2O=4.07, P2O5=0.12, "
        "compute the CIPW normative corundum content (wt%) and the Thornton-Tuttle "
        "differentiation index (normative quartz + orthoclase + albite + nepheline + leucite).",
        {"corundum": "number", "differentiation_index": "number"},
        {"repo": "petrocalc", "file": "tests/test_petrocalc.py", "license": "MIT"},
        ["cipw", "corundum", "differentiation-index"],
        {"numeric": [
            {"key": "corundum", "value": 0.800033, "tol": 0.2},
            {"key": "differentiation_index", "value": 83.013349, "tol": 1.0},
        ]},
    )

    # Ore deposits: arithmetic and interpretation checks on published project results.
    make_task(
        "ore-005", "ore-deposits", "Inflation across two unrelated spatial tasks", "core",
        "In the BC stream-sediment porphyry-Cu prospectivity study, random 5-fold CV reports "
        "AUC 0.922 and spatial block CV reports 0.876. On the Covertype task, random CV reports "
        "AUC 0.940 and spatial block CV reports 0.899. Compute the optimism gap (random minus "
        "spatial) for each task and their mean.",
        {"inflation_bc": "number", "inflation_covertype": "number", "mean_inflation": "number"},
        {"repo": "bc-prospectivity", "file": "README.md", "license": "MIT"},
        ["spatial-cv", "inflation", "cross-domain"],
        {"numeric": [
            {"key": "inflation_bc", "value": 0.046, "tol": 0.001},
            {"key": "inflation_covertype", "value": 0.041, "tol": 0.001},
            {"key": "mean_inflation", "value": 0.0435, "tol": 0.001},
        ]},
    )
    make_task(
        "ore-006", "ore-deposits", "Spatial-CV block-size dependence", "core",
        "On the Covertype spatial task, changing only the block size moves the measured "
        "inflation from +0.0067 at 1,000 rows to +0.1107 at 50,000 rows. Compute the span "
        "(difference) between these inflation values and state whether 'use spatial "
        "cross-validation' is a single well-defined instruction independent of block size.",
        {"inflation_span": "number", "single_well_defined_number": "boolean"},
        {"repo": "bc-prospectivity", "file": "README.md", "license": "MIT"},
        ["spatial-cv", "block-size", "leakage"],
        {"numeric": [{"key": "inflation_span", "value": 0.104, "tol": 0.001}],
         "booleans": [{"key": "single_well_defined_number", "value": False}]},
    )
    make_task(
        "ore-007", "ore-deposits", "Structured residual: slope and block interaction", "core",
        "In the controlled spatial-CV factorial experiment, with a spatially structured residual "
        "the measured inflation rises with locatability at slope +0.00139 per locatability unit; "
        "the block-size interaction has p = 0.53. Using the stated slope, predict the inflation "
        "increase for a 20-unit increase in locatability and state whether the block-size "
        "interaction is significant at the 0.05 level.",
        {"predicted_increase": "number", "block_size_interaction_significant": "boolean"},
        {"repo": "spatial-cv-lab", "file": "README.md", "license": "Apache-2.0"},
        ["spatial-cv", "factorial", "interaction"],
        {"numeric": [{"key": "predicted_increase", "value": 0.0278, "tol": 0.001}],
         "booleans": [{"key": "block_size_interaction_significant", "value": False}]},
    )
    make_task(
        "ore-008", "ore-deposits", "Locatability depends on the spatial grid", "core",
        "On the same feature set, changing only the spatial grid used to define position moves "
        "the locatability index from 1.76 (2x2 grid) to 3.72 (40x40 grid). Compute the ratio "
        "3.72 / 1.76 and state whether a published locatability index is directly comparable "
        "across studies that use different spatial partitions.",
        {"locatability_ratio": "number", "comparable_across_partitions": "boolean"},
        {"repo": "spatial-cv-lab", "file": "README.md", "license": "Apache-2.0"},
        ["spatial-cv", "locatability", "grid-dependence"],
        {"numeric": [{"key": "locatability_ratio", "value": 2.113636, "tol": 0.02}],
         "booleans": [{"key": "comparable_across_partitions", "value": False}]},
    )
    print(f"wrote {len(list(TASKS.glob('*.json')))} tasks and {len(list(ANSWERS.glob('*.json')))} answers")


if __name__ == "__main__":
    main()
