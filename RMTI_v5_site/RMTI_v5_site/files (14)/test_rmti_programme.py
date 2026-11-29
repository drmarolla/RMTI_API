# Copyright 2026 Cesar Marolla
# Licensed under the Apache License, Version 2.0 (see the LICENSE file in this repository).
"""Run:  python -m pytest test_rmti_programme.py     (or just: python test_rmti_programme.py)

These tests are the guard rails: they fail if a typed value drifts from the sourced data,
if the equation stops reproducing the preprint, or if the engine tiers change."""
import math

import rmti_programme as P

try:
    import rmti_elasticity as EL
except ImportError:                                   # package layout
    from oncology import rmti_elasticity as EL        # type: ignore

DATA = P.load_data()


def test_equation_reproduces_preprint_table_1():
    for row in DATA["preprint_reference_rows"]:
        R_now = row["L"] * row["E"] * row["V"] * (1 - row["rho_now"])
        R_after = row["L"] * row["E"] * row["V"] * (1 - row["rho_after"])
        assert abs(R_now - row["R_now"]) < 0.0015, row["name"]
        assert abs(R_after - row["R_after"]) < 0.0015, row["name"]


def test_programme_hcc_is_close_to_the_pearl_protocol_row():
    pearl = DATA["preprint_pearl_rows"][0]          # same E 0.60 and V 0.50 as the harmonised model
    r = P.build_case("hcc", DATA)
    assert abs(r["R_now"] - pearl["R_now"]) < 0.03


def test_ladder_fits_the_hcc_anchors():
    fit = P.fit_ladder(DATA["L_ladder_anchors"])
    assert fit["max_abs_residual"] <= 0.06
    assert 0.6 < fit["b"] < 0.8


def test_published_liver_text_values_are_reproducible():
    # rho now 0.207 (Lau-Min 2025: 20.7% reached second line), rho after 0.671, L*E*V = 0.325
    LEV = 0.258 / (1 - 0.207)
    assert abs(LEV * (1 - 0.671) - 0.107) < 0.0006
    assert abs(0.9 * 0.6 * 0.60 * (1 - 0.207) - 0.258) < 0.002


def test_derived_cohort_numbers():
    hcc = DATA["cancers"]["hcc"]["coverage_now"]
    assert hcc["n_cirrhosis_in_cohort"] - hcc["n_excluded_under_2y_followup"] == 10926
    assert abs(hcc["routine"] + hcc["inconsistent"] + hcc["none"] - 1.0) < 0.001
    lung = DATA["cancers"]["lung"]
    assert abs(P.incidence_pct_per_yr(lung["L"]["incidence_high"]) - 1.868) < 0.01
    assert abs(P.incidence_pct_per_yr(lung["L"]["incidence_low"]) - 0.645) < 1e-9
    assert abs(P.stage_shift(lung["stage_shift"]) - 0.637) < 0.005
    assert abs(P.stage_shift(DATA["cancers"]["hcc"]["stage_shift"]) - 0.585) < 0.005
    breast = DATA["cancers"]["breast"]["L"]["incidence_low"]
    assert abs(P.incidence_pct_per_yr(breast) - 0.285) < 0.005


def test_hcc_usual_care_rho_is_near_the_preprint_ladder():
    r = P.build_case("hcc", DATA)
    assert abs(r["inputs"]["rho_now"] - 0.20) < 0.06      # preprint usual care rung is 0.20


def test_pending_never_guesses():
    r = P.build_case("breast", DATA)
    assert r["status"] == "pending"
    assert set(r["missing"]) == {"stage_shift", "coverage_now"}
    assert "R_now" not in r


def test_complete_cases_and_ordering():
    hcc, lung = P.build_case("hcc", DATA), P.build_case("lung", DATA)
    assert hcc["status"] == lung["status"] == "complete"
    assert hcc["R_now"] > lung["R_now"]                   # cirrhosis hazard is higher than screened smokers
    for r in (hcc, lung):
        assert r["R_after"] < r["R_now"]
        assert 0 <= r["inputs"]["rho_now"] < r["inputs"]["rho_after"] < 1


def test_modifier_acts_on_log_incidence():
    base = P.build_case("lung", DATA, L_variant="high")
    adapted = P.adapt("lung", ["prior_breast_cancer_for_lung"], DATA, L_variant="high")["adapted"]
    b = base["ladder"]["b"]
    assert abs(adapted["L_unclipped"] - base["L_unclipped"] - b * math.log10(1.24)) < 1e-9
    assert adapted["R_now"] > base["R_now"]


def test_explanation_matches_exact_change():
    out = P.adapt("lung", ["copd_for_lung"], DATA, L_variant="high")
    exact = 100 * (out["adapted"]["R_now"] / out["base"]["R_now"] - 1)
    assert abs(out["explanation"]["pct_change_R"] - exact) < 1e-6


def test_elasticities_match_numerical_derivative():
    r = P.build_case("hcc", DATA)
    i = r["inputs"]
    f = lambda rho: i["L"] * i["E"] * i["V"] * (1 - rho)
    s = P.sensitivity(r)
    num = EL.numerical_elasticity(f, i["rho_now"])
    assert abs(num - s["eps_rho"]) < 1e-4
    assert s["eps_L"] == s["eps_E"] == s["eps_V"] == 1.0


def test_tiers_match_engine_if_available():
    try:
        from engine import TIER_BANDS, TIER_LABELS            # only inside the Streamlit site folder
    except Exception:
        return
    for (lo, hi), label in zip(TIER_BANDS, TIER_LABELS):
        assert P.tier_of((lo + hi) / 2) == label


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
