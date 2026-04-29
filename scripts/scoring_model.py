"""
Weighted multi-criteria site scoring model for BeanRoute Coffee.
Scores candidate sites on a 0–100 composite scale.
"""
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import Dict


# ── SCORING CRITERIA ─────────────────────────────────────────────────────────

@dataclass
class ScoringWeights:
    """Weights must sum to 1.0.  Adjust per cluster tier via class methods."""
    foot_traffic:       float = 0.28
    visibility:         float = 0.18
    accessibility:      float = 0.12
    population_density: float = 0.12
    competition_risk:   float = 0.15   # inverted — more competition = lower score
    rent_efficiency:    float = 0.10   # inverted — higher rent-to-revenue = lower score
    own_network_risk:   float = 0.05   # inverted — own-store proximity = lower score

    @classmethod
    def premium(cls) -> "ScoringWeights":
        """Premium tier: footfall and brand visibility matter more."""
        return cls(foot_traffic=0.30, visibility=0.22, accessibility=0.12,
                   population_density=0.10, competition_risk=0.12,
                   rent_efficiency=0.09, own_network_risk=0.05)

    @classmethod
    def economy(cls) -> "ScoringWeights":
        """Economy tier: rent efficiency and low competition matter more."""
        return cls(foot_traffic=0.22, visibility=0.12, accessibility=0.13,
                   population_density=0.14, competition_risk=0.18,
                   rent_efficiency=0.16, own_network_risk=0.05)

    def as_dict(self) -> Dict[str, float]:
        return self.__dict__


# ── NORMALISATION HELPERS ─────────────────────────────────────────────────────

def _minmax(series: pd.Series, invert: bool = False) -> pd.Series:
    lo, hi = series.min(), series.max()
    if hi == lo:
        return pd.Series(0.5, index=series.index)
    norm = (series - lo) / (hi - lo)
    return (1 - norm) if invert else norm


# ── SCORE COMPUTATION ─────────────────────────────────────────────────────────

def score_sites(sites: pd.DataFrame, weights: ScoringWeights = None) -> pd.DataFrame:
    """
    Compute composite site score (0–100) for each candidate site.

    Required columns in `sites`:
        foot_traffic_index, visibility_score, accessibility_score,
        population_1km, nearby_competitors_500m,
        projected_rent_to_revenue_pct, own_stores_within_1km
    """
    if weights is None:
        weights = ScoringWeights()

    df = sites.copy()

    # Individual component scores (0–1)
    df["s_foot_traffic"]       = _minmax(df["foot_traffic_index"])
    df["s_visibility"]         = _minmax(df["visibility_score"])
    df["s_accessibility"]      = _minmax(df["accessibility_score"])
    df["s_population"]         = _minmax(df["population_1km"])
    df["s_competition_risk"]   = _minmax(df["nearby_competitors_500m"],  invert=True)
    df["s_rent_efficiency"]    = _minmax(df["projected_rent_to_revenue_pct"], invert=True)
    df["s_own_network_risk"]   = _minmax(df["own_stores_within_1km"],    invert=True)

    w = weights
    df["composite_score"] = (
        df["s_foot_traffic"]     * w.foot_traffic       +
        df["s_visibility"]       * w.visibility         +
        df["s_accessibility"]    * w.accessibility      +
        df["s_population"]       * w.population_density +
        df["s_competition_risk"] * w.competition_risk   +
        df["s_rent_efficiency"]  * w.rent_efficiency    +
        df["s_own_network_risk"] * w.own_network_risk
    ) * 100

    df["composite_score"] = df["composite_score"].round(2)
    df["rank"] = df["composite_score"].rank(ascending=False, method="min").astype(int)

    df["recommendation"] = df["composite_score"].apply(
        lambda s: "Strong Go" if s >= 72 else (
            "Conditional Go" if s >= 58 else (
            "Watch"          if s >= 45 else "No-Go"))
    )

    cols_out = [
        "site_id","site_name","district","tier","proposed_store_type",
        "composite_score","rank","recommendation",
        "s_foot_traffic","s_visibility","s_accessibility",
        "s_population","s_competition_risk","s_rent_efficiency","s_own_network_risk",
        "foot_traffic_index","visibility_score","accessibility_score",
        "population_1km","nearby_competitors_500m",
        "projected_rent_to_revenue_pct","own_stores_within_1km",
        "revenue_forecast_vnd_m","capex_estimate_vnd_m","payback_months_estimate",
    ]
    return df[[c for c in cols_out if c in df.columns]].sort_values("rank")


# ── SENSITIVITY ANALYSIS ──────────────────────────────────────────────────────

def sensitivity_analysis(sites: pd.DataFrame,
                          base_weights: ScoringWeights = None,
                          n_scenarios: int = 500,
                          seed: int = 42) -> pd.DataFrame:
    """
    Monte-Carlo sensitivity: randomly perturb weights and record rank of each site.
    Returns DataFrame with rank-stability statistics per site.
    """
    if base_weights is None:
        base_weights = ScoringWeights()

    rng = np.random.default_rng(seed)
    rank_records = {sid: [] for sid in sites["site_id"]}

    w_arr = np.array(list(base_weights.as_dict().values()), dtype=float)
    n_w   = len(w_arr)

    for _ in range(n_scenarios):
        noise    = rng.uniform(0.7, 1.3, size=n_w)
        w_perturbed = (w_arr * noise)
        w_perturbed /= w_perturbed.sum()
        wobj = ScoringWeights(**dict(zip(base_weights.as_dict().keys(), w_perturbed)))
        scored = score_sites(sites, wobj)
        for _, row in scored.iterrows():
            rank_records[row["site_id"]].append(row["rank"])

    summary = []
    for sid, ranks in rank_records.items():
        summary.append({
            "site_id": sid,
            "median_rank": int(np.median(ranks)),
            "rank_p25":    int(np.percentile(ranks, 25)),
            "rank_p75":    int(np.percentile(ranks, 75)),
            "rank_std":    round(float(np.std(ranks)), 2),
            "rank_stability": "High" if np.std(ranks) < 1.5 else (
                              "Medium" if np.std(ranks) < 3.0 else "Low"),
        })
    return pd.DataFrame(summary).sort_values("median_rank")


# ── BOE (BOX OF ECONOMY) ──────────────────────────────────────────────────────

def compute_boe(revenue_forecast_vnd_m: float,
                monthly_rent_vnd_m: float,
                capex_vnd_m: float,
                store_type: str = "Standard") -> dict:
    """
    Compute a simplified Box-of-Economy (P&L proxy) for site evaluation.
    Returns a dict with all P&L line items and key ratios.
    """
    COGS_PCT   = {"Kiosk": 0.30, "Standard": 0.31, "Flagship": 0.32}
    LABOR_PCT  = {"Kiosk": 0.13, "Standard": 0.16, "Flagship": 0.18}
    UTIL_PCT   = {"Kiosk": 0.04, "Standard": 0.055, "Flagship": 0.065}
    MKTG_PCT   = {"Kiosk": 0.02, "Standard": 0.03,  "Flagship": 0.035}
    OTHER_PCT  = {"Kiosk": 0.03, "Standard": 0.035, "Flagship": 0.04}

    stype = store_type
    rev   = revenue_forecast_vnd_m
    cogs  = round(rev * COGS_PCT[stype], 2)
    gp    = round(rev - cogs, 2)
    labor = round(rev * LABOR_PCT[stype], 2)
    util  = round(rev * UTIL_PCT[stype], 2)
    mktg  = round(rev * MKTG_PCT[stype], 2)
    other = round(rev * OTHER_PCT[stype], 2)
    ebitda = round(gp - monthly_rent_vnd_m - labor - util - mktg - other, 2)

    payback = round(capex_vnd_m / ebitda) if ebitda > 0 else None

    return {
        "revenue_vnd_m":       round(rev, 2),
        "cogs_vnd_m":          cogs,
        "gross_profit_vnd_m":  gp,
        "gross_margin_pct":    round(gp / rev * 100, 1),
        "monthly_rent_vnd_m":  round(monthly_rent_vnd_m, 2),
        "labor_cost_vnd_m":    labor,
        "utilities_vnd_m":     util,
        "marketing_vnd_m":     mktg,
        "other_opex_vnd_m":    other,
        "total_opex_vnd_m":    round(monthly_rent_vnd_m + labor + util + mktg + other, 2),
        "ebitda_vnd_m":        ebitda,
        "ebitda_margin_pct":   round(ebitda / rev * 100, 1) if rev else 0,
        "rent_to_revenue_pct": round(monthly_rent_vnd_m / rev * 100, 1),
        "capex_vnd_m":         capex_vnd_m,
        "payback_months":      payback,
    }
