# Copyright 2026 Cesar Marolla
# Licensed under the Apache License, Version 2.0 (see the LICENSE file in this repository).
"""
rmti_programme.py -- one set of input operators for every cancer.

RESEARCH PROTOTYPE. Not validated against outcomes. Not a medical device.

The RMTI equation is not changed here:  R = L * E * V * (1 - rho)   (Equation 2).
What this module fixes is HOW each input is computed from published cohort numbers,
with the SAME rule for every cancer, so that R values can be compared without bias:

    L    annual incidence i (percent per year, from a cohort) -> rubric ladder fitted to the
         HCC anchors:  L = a + b * log10(i), clipped to [L_floor, 0.95]
    E    held equal across cancers (0.60), as in preprint Table 2, until a measured footprint exists
    V    held equal across cancers (0.50), as in preprint Table 2, until a validated instrument exists
    rho  rho = (1 - late_with / late_without) * effective_coverage
         (the programme effect on late-stage presentation, times the share effectively covered)

Every input is tagged D (from a cohort number), R (rubric choice) or S (scenario assumption).
New evidence, biology or external factors enter as MODIFIERS (hazard ratios and similar) that act
on one input, and the change in R is explained with the elasticities of rmti_elasticity.py.

Data live in rmti_programme_data.json so they can be edited without touching this code.
"""
import json
import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional

try:                                       # package layout, script layout, or flat repo
    from . import rmti_elasticity as _el
except ImportError:                        # pragma: no cover
    try:
        from oncology import rmti_elasticity as _el
    except ImportError:
        import rmti_elasticity as _el

DATA_PATH = Path(__file__).with_name("rmti_programme_data.json")

# Tier bands as in the engine (Equation 2 tiers); checked against engine.TIER_BANDS in the tests.
TIER_EDGES = [(0.05, "Tier 1 - Low"), (0.15, "Tier 2 - Moderate"), (0.35, "Tier 3 - High"),
              (0.60, "Tier 4 - Severe"), (float("inf"), "Tier 5 - Critical")]


def load_data(path: Path = DATA_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def tier_of(R: float) -> str:
    for edge, label in TIER_EDGES:
        if R < edge:
            return label
    return TIER_EDGES[-1][1]


# ----------------------------------------------------------------------------------------- operators
def annualise(p: float, years: float) -> float:
    """Constant-hazard annual probability from a cumulative proportion p over `years`."""
    if not 0.0 <= p < 1.0 or years <= 0:
        raise ValueError("need 0 <= p < 1 and years > 0")
    return 1.0 - (1.0 - p) ** (1.0 / years)


def incidence_pct_per_yr(spec: dict) -> float:
    """Annual incidence in percent per year from one data block (three accepted forms)."""
    if "per_100k_person_years" in spec:
        return spec["per_100k_person_years"] / 1000.0
    mode = spec.get("mode", "cumulative_proportion")
    if mode == "person_years":
        return 100.0 * spec["events"] / (spec["n"] * spec["years"])
    if mode == "cumulative_proportion":
        return 100.0 * annualise(spec["events"] / spec["n"], spec["years"])
    raise ValueError(f"unknown incidence mode {mode}")


def fit_ladder(anchors: Iterable[dict]) -> Dict[str, float]:
    """Least-squares L = a + b*log10(incidence in percent per year) through the HCC anchors."""
    pts = [(math.log10(a["incidence_pct_per_yr"]), a["L"]) for a in anchors]
    n = len(pts)
    sx = sum(x for x, _ in pts)
    sy = sum(y for _, y in pts)
    sxx = sum(x * x for x, _ in pts)
    sxy = sum(x * y for x, y in pts)
    b = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    a = (sy - b * sx) / n
    resid = max(abs(y - (a + b * x)) for x, y in pts)
    return {"a": a, "b": b, "max_abs_residual": resid}


def stage_shift(spec: Optional[dict]) -> Optional[float]:
    """rho_full = 1 - (late-stage share with the programme) / (late-stage share without it)."""
    if not spec:
        return None
    if "early_with" in spec:
        late_with, late_without = 1.0 - spec["early_with"], 1.0 - spec["early_without"]
    else:
        late_with = spec["late_with_events"] / spec["late_with_n"]
        late_without = spec["late_without_events"] / spec["late_without_n"]
    return 1.0 - late_with / late_without


def effective_coverage(spec: Optional[dict], inconsistent_weight: float) -> Optional[float]:
    """Share effectively covered: routine counts fully, inconsistent counts by the scenario weight."""
    if not spec:
        return None
    if spec["mode"] == "adherence_split":
        return spec["routine"] + inconsistent_weight * spec["inconsistent"]
    if spec["mode"] == "uptake":
        return spec["value"]
    raise ValueError(f"unknown coverage mode {spec['mode']}")


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


# ----------------------------------------------------------------------------------------- the model
def build_case(key: str, data: Optional[dict] = None, L_variant: str = "central",
               coverage_after: Optional[float] = None, modifiers: Iterable[dict] = ()) -> dict:
    """Inputs and R for one cancer. If evidence is missing the status is 'pending' and nothing is guessed."""
    data = data or load_data()
    const, c = data["constants"], data["cancers"][key]
    fit = fit_ladder(data["L_ladder_anchors"])
    a, b = fit["a"], fit["b"]
    missing: List[str] = []
    tags = {}

    # --- L ------------------------------------------------------------------------------------
    Ls = c["L"]
    if "row" in Ls:
        L_raw, inc = Ls["row"], None
        tags["L"] = "D+R"
    else:
        lo, hi = incidence_pct_per_yr(Ls["incidence_low"]), incidence_pct_per_yr(Ls["incidence_high"])
        inc = {"low": lo, "high": hi, "central": math.sqrt(lo * hi)}[L_variant]
        L_raw = a + b * math.log10(inc)
        tags["L"] = "D+R"
    applied = []
    for m in modifiers:
        if m["target"] == "L":
            L_raw += b * math.log10(m["factor"])        # a hazard ratio acts on incidence, i.e. on log10(i)
            applied.append(m["id"])
    L = _clip(L_raw, const["L_floor"], 0.95)

    # --- E and V (held equal across cancers) ------------------------------------------------------
    E, V = const["E_default"], const["V_default"]
    tags["E"] = tags["V"] = "R"
    for m in modifiers:
        if m["target"] == "E":
            E = _clip(E * m["factor"], 0.05, 0.95); applied.append(m["id"])
        if m["target"] == "V":
            V = _clip(V * m["factor"], 0.05, 0.95); applied.append(m["id"])

    # --- rho ------------------------------------------------------------------------------------
    rho_full = stage_shift(c.get("stage_shift"))
    cov_now = effective_coverage(c.get("coverage_now"), const["inconsistent_weight"])
    if rho_full is None:
        missing.append("stage_shift")
    if cov_now is None:
        missing.append("coverage_now")
    cov_after = coverage_after if coverage_after is not None else const["coverage_after_scenario"]
    inputs = {"L": L, "E": E, "V": V}
    out = {"key": key, "label": c["label"], "L_variant": L_variant, "incidence_pct_per_yr": inc,
           "L_unclipped": L_raw, "ladder": fit, "applied_modifiers": applied,
           "rho_full": rho_full, "coverage_now": cov_now, "coverage_after": cov_after,
           "tags": {**tags, "rho_now": "D", "rho_after": "D+S"}, "missing": missing,
           "needs": c.get("needs", [])}
    if missing:
        out.update(status="pending", inputs=inputs)
        return out
    rho_now = _clip(rho_full * cov_now, 0.0, const["rho_cap"])
    rho_after = _clip(rho_full * cov_after, 0.0, const["rho_cap"])
    inputs.update(rho_now=rho_now, rho_after=rho_after)
    R_now = L * E * V * (1 - rho_now)
    R_after = L * E * V * (1 - rho_after)
    out.update(status="complete", inputs=inputs, R_now=R_now, R_after=R_after,
               tier_now=tier_of(R_now), tier_after=tier_of(R_after),
               pct_change=100.0 * (R_after / R_now - 1.0))
    return out


def run_all(data: Optional[dict] = None, **kw) -> Dict[str, dict]:
    data = data or load_data()
    return {k: build_case(k, data, **kw) for k in data["cancers"]}


def l_range(key: str, data: Optional[dict] = None) -> Dict[str, Optional[float]]:
    """R now for the low, central and high incidence estimates (shows how much L uncertainty matters)."""
    data = data or load_data()
    if "row" in data["cancers"][key]["L"]:
        r = build_case(key, data)
        return {"low": r.get("R_now"), "central": r.get("R_now"), "high": r.get("R_now")}
    return {v: build_case(key, data, L_variant=v).get("R_now") for v in ("low", "central", "high")}


# ----------------------------------------------------------------------------------------- elasticity layer
def sensitivity(result: dict, rel: float = 0.20, rho_abs: float = 0.05) -> Dict[str, float]:
    """Which input moves R most. Uses the closed forms of rmti_elasticity (R now).
    Returns elasticities and the exact percent change in R for a relative change `rel` in L, E, V and an
    absolute change `rho_abs` in rho."""
    i = result["inputs"]
    el = _el.elasticities(i["L"], i["E"], i["V"], i["rho_now"])
    return {
        "eps_L": el["L"], "eps_E": el["E"], "eps_V": el["V"], "eps_rho": el["rho"],
        "pct_R_if_L_up": 100.0 * rel, "pct_R_if_E_up": 100.0 * rel, "pct_R_if_V_up": 100.0 * rel,
        "pct_R_if_rho_up": 100.0 * _el.relative_R_error_from_rho_error(i["rho_now"], rho_abs),
    }


def explain_change(before: dict, after: dict) -> Dict[str, float]:
    """Attribute the change in R now between two builds (for example before and after a modifier or new
    evidence) to L, E, V and (1 - rho), with the exact percent change."""
    b, a = before["inputs"], after["inputs"]
    return _el.log_decomposition({k: b[k] for k in ("L", "E", "V")} | {"rho": b["rho_now"]},
                                 {k: a[k] for k in ("L", "E", "V")} | {"rho": a["rho_now"]})


def adapt(key: str, modifier_ids: Iterable[str], data: Optional[dict] = None, **kw) -> dict:
    """Rebuild a case with named modifiers from the data file (new biology or external factors)
    and explain the change against the unmodified case."""
    data = data or load_data()
    chosen = [m for m in data["modifiers"] if m["id"] in set(modifier_ids)]
    base = build_case(key, data, **kw)
    new = build_case(key, data, modifiers=chosen, **kw)
    out = {"base": base, "adapted": new, "modifiers": chosen}
    if base["status"] == "complete" and new["status"] == "complete":
        out["explanation"] = explain_change(base, new)
    return out


# ----------------------------------------------------------------------------------------- report
def report(data: Optional[dict] = None) -> str:
    data = data or load_data()
    lines = ["RMTI harmonised programme model (research prototype)", ""]
    for k, r in run_all(data).items():
        i = r["inputs"]
        lines.append(f"{r['label']}  [{r['status']}]")
        lines.append(f"  L {i['L']:.3f} (variant {r['L_variant']}, incidence "
                     f"{r['incidence_pct_per_yr'] if r['incidence_pct_per_yr'] is None else round(r['incidence_pct_per_yr'], 3)} %/yr)  "
                     f"E {i['E']:.2f}  V {i['V']:.2f}")
        if r["status"] == "complete":
            lines.append(f"  rho now {i['rho_now']:.3f} -> after {i['rho_after']:.3f}  "
                         f"(programme effect {r['rho_full']:.3f}, coverage {r['coverage_now']:.3f} -> {r['coverage_after']:.2f})")
            lines.append(f"  R {r['R_now']:.4f} ({r['tier_now']}) -> {r['R_after']:.4f} ({r['tier_after']}), {r['pct_change']:+.0f}%")
            lr = l_range(k, data)
            lines.append(f"  R now across incidence estimates: low {lr['low']:.4f}, central {lr['central']:.4f}, high {lr['high']:.4f}")
            s = sensitivity(r)
            lines.append(f"  elasticities: L {s['eps_L']:.0f}, E {s['eps_E']:.0f}, V {s['eps_V']:.0f}, rho {s['eps_rho']:+.2f}")
        else:
            lines.append("  PENDING, missing: " + ", ".join(r["missing"]))
            for n in r["needs"]:
                lines.append("    needs: " + n)
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
