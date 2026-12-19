"""Lithium conversions shared by the Li tasks.

The reference validator recomputes the same values independently from the
atomic masses, so these functions are a convenience, not the only source.
"""
from __future__ import annotations

M_LI = 6.94
M_O = 16.00
M_LI2O = 2 * M_LI + M_O


def li2o_wt_to_li_ppm(li2o_wt: float) -> float:
    """wt% Li2O -> ppm Li (element)."""
    return li2o_wt * (2 * M_LI / M_LI2O) * 10_000


def li_mg_per_l_to_ppm(li_mg_l: float, density_g_ml: float) -> float:
    """mg/L Li in a brine of the given density (g/mL) -> ppm by mass."""
    if density_g_ml <= 0:
        raise ValueError("density must be positive")
    return li_mg_l / density_g_ml
