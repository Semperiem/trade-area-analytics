#!/usr/bin/env python3
"""
BeanRoute Coffee — Trade Area Analytics Portfolio Project
Synthetic data generator. All entities, revenues, and addresses are fictional.
Run from repo root: python scripts/generate_data.py
"""

import pandas as pd
import numpy as np
from datetime import date
from dateutil.relativedelta import relativedelta
import os, math

RNG = np.random.default_rng(42)
os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)

ANALYSIS_END = date(2024, 12, 31)

# ── CLUSTER DEFINITIONS ───────────────────────────────────────────────────────
CLUSTER_ROWS = [
    ("CLU-A","CBD Core",         "Premium", 10.7769,106.6990,12.4, 12,"Stable"),
    ("CLU-B","North Ring",       "Mid",     10.8200,106.6750,28.7, 10,"Growing"),
    ("CLU-C","South Belt",       "Mid",     10.7380,106.7100,34.2,  9,"Growing"),
    ("CLU-D","West Hub",         "Economy", 10.7540,106.6590,22.8,  7,"Stable"),
    ("CLU-E","East Corridor",    "Premium", 10.8050,106.7520,45.1, 11,"Growing"),
    ("CLU-F","University Belt",  "Economy", 10.8700,106.7600,31.5,  6,"Stable"),
    ("CLU-G","Suburban North",   "Economy", 10.8850,106.6100,89.3,  4,"Watch"),
    ("CLU-H","Airport Corridor", "Mid",     10.8020,106.6580,18.9,  6,"Stable"),
]
clusters = pd.DataFrame(
    CLUSTER_ROWS,
    columns=["cluster_id","cluster_name","tier","lat_center","lon_center",
             "area_sqkm","store_target","cluster_status"],
)

# ── DISTRICT → CLUSTER MAP ────────────────────────────────────────────────────
DISTRICT_MAP = {
    "District 1": ("CLU-A", 10.7769,106.7009),
    "District 3": ("CLU-A", 10.7769,106.6890),
    "District 4": ("CLU-C", 10.7590,106.7040),
    "District 5": ("CLU-D", 10.7540,106.6720),
    "District 6": ("CLU-D", 10.7490,106.6390),
    "District 7": ("CLU-C", 10.7322,106.7219),
    "District 8": ("CLU-C", 10.7377,106.6778),
    "District 10":("CLU-D", 10.7740,106.6680),
    "Binh Thanh": ("CLU-B", 10.8118,106.7098),
    "Phu Nhuan":  ("CLU-H", 10.7993,106.6793),
    "Tan Binh":   ("CLU-H", 10.8012,106.6535),
    "Go Vap":     ("CLU-B", 10.8383,106.6691),
    "District 2": ("CLU-E", 10.7870,106.7512),
    "Thu Duc":    ("CLU-E", 10.8530,106.7540),
    "Linh Trung": ("CLU-F", 10.8700,106.7650),
    "Hoc Mon":    ("CLU-G", 10.8886,106.5940),
}
CLUSTER_TIER = {row[0]: row[2] for row in CLUSTER_ROWS}

# ── REVENUE / RENT / SIZE / CAPEX BENCHMARKS (VND millions) ──────────────────
REV_BENCH = {
    ("Kiosk",   "Premium"):  (155, 285), ("Kiosk",   "Mid"):      (90,  165),
    ("Kiosk",   "Economy"):  (55,  105), ("Standard","Premium"):  (385, 695),
    ("Standard","Mid"):      (225, 415), ("Standard","Economy"):  (120, 230),
    ("Flagship","Premium"):  (625, 995), ("Flagship","Mid"):      (385, 635),
    ("Flagship","Economy"):  (225, 395),
}
RENT_BENCH = {
    ("Kiosk",   "Premium"):  (38,  68),  ("Kiosk",   "Mid"):      (22,  42),
    ("Kiosk",   "Economy"):  (12,  28),  ("Standard","Premium"):  (92,  168),
    ("Standard","Mid"):      (52,  98),  ("Standard","Economy"):  (28,  58),
    ("Flagship","Premium"):  (185, 335), ("Flagship","Mid"):      (102, 198),
    ("Flagship","Economy"):  (58,  118),
}
CAPEX_RANGE = {"Kiosk": (350,650), "Standard": (650,1300), "Flagship": (1300,2600)}
SIZE_RANGE  = {"Kiosk": (22,38),   "Standard": (42,82),    "Flagship": (85,160)}

# ── STORE MASTER SPEC ─────────────────────────────────────────────────────────
# (store_id, name, district, stype, opening_date, status, floor, vis, acc, comp_500m)
STORE_SPECS = [
    ("BR-001","Nguyễn Huệ Flagship",     "District 1","Flagship","2021-03-15","Active",  1,5,5,8),
    ("BR-002","Đồng Khởi Premium",       "District 1","Standard","2021-06-01","Active",  1,5,5,7),
    ("BR-003","Lê Lợi Central",          "District 1","Standard","2022-01-10","Active",  1,4,5,9),
    ("BR-004","Hàm Nghi Tower",          "District 1","Kiosk",   "2022-04-01","Active",  2,3,4,6),
    ("BR-005","Pasteur Corner",          "District 1","Standard","2023-02-14","Active",  1,4,4,7),
    ("BR-006","Nam Kỳ Khởi Nghĩa",      "District 3","Standard","2021-09-01","Active",  1,4,5,5),
    ("BR-007","Đinh Tiên Hoàng Flagship","District 3","Flagship","2022-07-01","Active",  1,5,4,6),
    ("BR-008","Võ Thị Sáu",             "District 3","Standard","2023-05-01","Active",  1,3,4,4),
    ("BR-009","Trần Hưng Đạo D4",       "District 4","Standard","2022-03-01","Active",  1,3,4,5),
    ("BR-010","Khánh Hội Kiosk",        "District 4","Kiosk",   "2023-08-01","Active",  1,2,3,3),
    ("BR-011","An Dương Vương",         "District 5","Standard","2021-11-15","Active",  1,3,4,4),
    ("BR-012","Sư Vạn Hạnh",           "District 5","Kiosk",   "2022-09-01","Active",  1,3,3,3),
    ("BR-013","Phạm Đình Hổ",          "District 6","Standard","2023-01-15","Active",  1,2,3,3),
    ("BR-014","Minh Phụng Kiosk",      "District 6","Kiosk",   "2023-06-01","Active",  1,2,3,2),
    ("BR-015","Phú Mỹ Hưng Crescent",  "District 7","Flagship","2021-04-01","Active",  1,5,4,6),
    ("BR-016","Nguyễn Lương Bằng",     "District 7","Standard","2022-02-01","Active",  1,4,4,5),
    ("BR-017","Lotte Mart D7 Kiosk",   "District 7","Kiosk",   "2022-10-01","Active",  3,4,5,7),
    ("BR-018","Tân Quy Corner",        "District 7","Standard","2023-09-01","Active",  1,3,3,4),
    ("BR-019","Tân Phong",             "District 7","Standard","2024-01-15","Active",  1,3,4,3),
    ("BR-020","Nguyễn Chí Thanh D8",   "District 8","Standard","2022-05-01","Active",  1,3,3,3),
    ("BR-021","Nguyễn Văn Cừ D10",     "District 10","Standard","2021-08-01","Active", 1,3,4,4),
    ("BR-022","Ba Tháng Hai",          "District 10","Kiosk",  "2022-11-01","Active",  1,3,3,3),
    ("BR-023","Điện Biên Phủ BT",      "Binh Thanh","Flagship","2021-07-01","Active",  1,4,4,5),
    ("BR-024","Xô Viết Nghệ Tĩnh",    "Binh Thanh","Standard","2022-01-15","Active",  1,4,4,5),
    ("BR-025","Ung Văn Khiêm",         "Binh Thanh","Standard","2022-06-01","Active",  1,3,4,4),
    ("BR-026","Bùi Hữu Nghĩa Kiosk",   "Binh Thanh","Kiosk",  "2023-03-01","Active",  1,3,3,4),
    ("BR-027","Hoàng Hoa Thám BT",    "Binh Thanh","Standard","2024-02-01","Active",  1,3,4,3),
    ("BR-028","Phan Đăng Lưu",        "Phu Nhuan", "Standard","2021-10-01","Active",  1,4,4,5),
    ("BR-029","Hoàng Văn Thụ",        "Phu Nhuan", "Kiosk",  "2022-08-01","Active",  1,3,3,4),
    ("BR-030","Nguyễn Kiệm",          "Phu Nhuan", "Standard","2023-11-01","Active",  1,3,4,3),
    ("BR-031","Trường Chinh TB",       "Tan Binh",  "Standard","2022-03-15","Active",  1,4,4,5),
    ("BR-032","Cộng Hòa Flagship",     "Tan Binh",  "Flagship","2021-12-01","Active",  1,4,5,6),
    ("BR-033","Lũy Bán Bích",          "Tan Binh",  "Standard","2022-07-15","Active",  1,3,4,4),
    ("BR-034","Tân Bình Mall Kiosk",   "Tan Binh",  "Kiosk",  "2023-04-01","Active",  2,4,5,5),
    ("BR-035","Lê Quang Định",        "Go Vap",    "Standard","2022-09-01","Active",  1,3,4,4),
    ("BR-036","Nơ Trang Long",         "Go Vap",    "Standard","2023-02-01","Active",  1,3,3,3),
    ("BR-037","Nguyễn Oanh Kiosk",    "Go Vap",    "Kiosk",  "2023-07-01","Active",  1,3,3,2),
    ("BR-038","Thảo Điền Flagship",   "District 2","Flagship","2021-05-01","Active",  1,5,4,4),
    ("BR-039","Vincom Megamall D2",    "District 2","Standard","2022-04-15","Active",  2,5,5,6),
    ("BR-040","An Phú",               "District 2","Standard","2023-01-01","Active",  1,4,4,4),
    ("BR-041","Võ Văn Ngân",          "Thu Duc",   "Standard","2022-06-15","Active",  1,3,4,4),
    ("BR-042","Kha Vạn Cân Kiosk",    "Thu Duc",   "Kiosk",  "2023-05-01","Active",  1,3,3,3),
    ("BR-043","Linh Trung University", "Linh Trung","Standard","2022-08-01","Active",  1,3,4,2),
    ("BR-044","Võ Văn Ngân Univ",     "Linh Trung","Kiosk",  "2023-10-01","Active",  1,2,3,2),
    ("BR-045","Hóc Môn Market",       "Hoc Mon",   "Standard","2022-11-01","Active",  1,2,3,2),
    # Closed / Relocated
    ("BR-046","Bến Thành Kiosk",      "District 1","Kiosk",  "2021-01-01","Closed",   1,2,3,8),
    ("BR-047","Thái Văn Lung",        "District 1","Standard","2021-03-01","Relocated",1,3,3,8),
    ("BR-048","Trần Não D2",          "District 2","Kiosk",  "2021-06-01","Closed",   1,2,2,5),
    ("BR-049","Huỳnh Tấn Phát D7",   "District 7","Standard","2021-08-01","Closed",   1,2,2,3),
    ("BR-050","Tô Ký Hoc Mon",        "Hoc Mon",   "Kiosk",  "2021-10-01","Closed",   1,1,2,1),
]

def make_stores():
    rows = []
    for spec in STORE_SPECS:
        sid, name, district, stype, od, status, floor, vis, acc, comp = spec
        cluster_id, lat_c, lon_c = DISTRICT_MAP[district]
        tier = CLUSTER_TIER[cluster_id]
        lat  = lat_c  + RNG.uniform(-0.008, 0.008)
        lon  = lon_c  + RNG.uniform(-0.008, 0.008)
        size = int(RNG.integers(*SIZE_RANGE[stype]))
        rent = round(RNG.uniform(*RENT_BENCH[(stype, tier)]), 1)
        capex = round(RNG.uniform(*CAPEX_RANGE[stype]))
        own_1km = int(RNG.integers(0, 3))
        # closure date for non-active stores
        od_date = date.fromisoformat(od)
        if status == "Closed":
            close_date = (od_date + relativedelta(months=int(RNG.integers(10, 22)))).isoformat()
        elif status == "Relocated":
            close_date = (od_date + relativedelta(months=int(RNG.integers(18, 30)))).isoformat()
        else:
            close_date = None
        rows.append({
            "store_id": sid, "store_name": name, "district": district,
            "cluster_id": cluster_id, "cluster_name": next(r[1] for r in CLUSTER_ROWS if r[0]==cluster_id),
            "cluster_tier": tier, "store_type": stype, "floor_level": floor,
            "size_sqm": size, "latitude": round(lat,6), "longitude": round(lon,6),
            "opening_date": od, "close_date": close_date, "status": status,
            "monthly_rent_vnd_m": rent, "capex_vnd_m": capex,
            "visibility_score": vis, "accessibility_score": acc,
            "nearby_competitors_500m": comp, "own_stores_within_1km": own_1km,
            "lease_term_years": int(RNG.choice([3,3,3,5,5])),
            "next_renewal_date": (od_date + relativedelta(years=int(RNG.choice([3,5])))).isoformat(),
        })
    return pd.DataFrame(rows)

stores = make_stores()
stores.to_csv("data/raw/stores.csv", index=False)
print(f"✓ stores.csv                 {len(stores)} rows")

# ── MONTHLY PERFORMANCE ───────────────────────────────────────────────────────
SEASONALITY = {1:1.08,2:1.06,3:1.04,4:1.02,5:0.96,6:0.94,
               7:0.92,8:0.91,9:0.93,10:0.97,11:1.03,12:1.12}

# Per-store fixed performance multiplier (some stars, some laggards)
store_perf_mult = {r["store_id"]: RNG.uniform(0.82, 1.18) for _, r in stores.iterrows()}

def ramp_factor(month_num: int) -> float:
    """Returns revenue ramp-up factor for post-opening month N."""
    if   month_num <= 3:   return RNG.uniform(0.52, 0.65)
    elif month_num <= 6:   return RNG.uniform(0.65, 0.78)
    elif month_num <= 12:  return RNG.uniform(0.78, 0.92)
    elif month_num <= 18:  return RNG.uniform(0.92, 1.02)
    else:                  return RNG.uniform(0.96, 1.08)

def build_performance():
    rows = []
    for _, s in stores.iterrows():
        sid      = s["store_id"]
        stype    = s["store_type"]
        tier     = s["cluster_tier"]
        rent     = s["monthly_rent_vnd_m"]
        pm       = store_perf_mult[sid]
        od       = date.fromisoformat(s["opening_date"])
        end_d    = date.fromisoformat(str(s["close_date"])) if (s["close_date"] and str(s["close_date"]) not in ("nan","None","")) else ANALYSIS_END

        # Mature baseline revenue (at 100% ramp)
        lo, hi = REV_BENCH[(stype, tier)]
        mature_rev = RNG.uniform(lo, hi) * pm

        # Forecast is set once at opening (slightly optimistic)
        forecast_base = mature_rev * RNG.uniform(0.97, 1.10)

        cur = date(od.year, od.month, 1)
        month_num = 0
        while cur <= min(end_d, ANALYSIS_END):
            month_num += 1
            ramp = ramp_factor(month_num)
            season = SEASONALITY[cur.month]
            noise  = RNG.uniform(0.96, 1.04)
            rev_actual = round(mature_rev * ramp * season * noise, 1)

            # Forecast grows modestly (3-5% annually) from forecast_base
            year_offset = (cur.year - od.year) + (cur.month - od.month) / 12
            fcst = round(forecast_base * (1 + 0.03 * year_offset) * season, 1)
            fcst = max(fcst, 10.0)

            # P&L model
            cogs_pct   = RNG.uniform(0.28, 0.34)
            labor_pct  = RNG.uniform(0.14, 0.19)
            util_pct   = RNG.uniform(0.04, 0.07)
            mktg_pct   = RNG.uniform(0.02, 0.04)
            other_pct  = RNG.uniform(0.03, 0.05)

            cogs      = round(rev_actual * cogs_pct, 1)
            gp        = round(rev_actual - cogs, 1)
            labor     = round(rev_actual * labor_pct, 1)
            util      = round(rev_actual * util_pct, 1)
            mktg      = round(rev_actual * mktg_pct, 1)
            other_op  = round(rev_actual * other_pct, 1)
            ebitda    = round(gp - rent - labor - util - mktg - other_op, 1)

            customers = int(rev_actual * 1000 / RNG.uniform(55, 85))  # avg ticket VND k
            avg_ticket= round(rev_actual * 1000 / customers, 0) if customers else 0

            rows.append({
                "store_id": sid, "year_month": cur.isoformat()[:7],
                "post_opening_month": month_num,
                "revenue_actual_vnd_m": rev_actual,
                "revenue_forecast_vnd_m": fcst,
                "variance_pct": round((rev_actual - fcst) / fcst * 100, 2),
                "customer_count": customers,
                "avg_ticket_vnd_k": avg_ticket,
                "cogs_vnd_m": cogs, "gross_profit_vnd_m": gp,
                "gross_margin_pct": round(gp / rev_actual * 100, 1) if rev_actual else 0,
                "monthly_rent_vnd_m": rent, "labor_cost_vnd_m": labor,
                "utilities_vnd_m": util, "marketing_vnd_m": mktg,
                "other_opex_vnd_m": other_op,
                "ebitda_vnd_m": ebitda,
                "ebitda_margin_pct": round(ebitda / rev_actual * 100, 1) if rev_actual else 0,
                "rent_to_revenue_pct": round(rent / rev_actual * 100, 1) if rev_actual else 0,
            })
            cur += relativedelta(months=1)
    return pd.DataFrame(rows)

perf = build_performance()
perf.to_csv("data/raw/store_monthly_performance.csv", index=False)
print(f"✓ store_monthly_performance.csv  {len(perf)} rows")

# ── CANDIDATE SITES ───────────────────────────────────────────────────────────
SITE_SPECS = [
    ("SITE-01","Vincom Center D1",    "District 1","Premium", "Flagship",130,185,5,5,92,5,6,9200,22000,"Under Review"),
    ("SITE-02","Lê Thánh Tôn Corner","District 1","Premium", "Standard", 62,145,4,4,79,4,7,7800,18500,"Under Review"),
    ("SITE-03","Sala Đại Quang Minh", "District 2","Premium", "Flagship",145,198,5,5,88,2,2,4200,11000,"Approved"),
    ("SITE-04","Mạc Đĩnh Chi",       "District 3","Premium", "Standard", 58,118,4,5,74,3,5,6500,15000,"Under Review"),
    ("SITE-05","Emart Go Vap",        "Go Vap",    "Mid",     "Standard", 55, 68,3,4,65,2,3,5500,14000,"Approved"),
    ("SITE-06","Him Lam Phu An",     "District 9","Mid",     "Standard", 50, 72,3,3,58,1,2,3800,10500,"Under Review"),
    ("SITE-07","Vinhomes Grand Park", "District 9","Mid",     "Flagship",118, 82,4,4,76,0,1,8500,22000,"Approved"),
    ("SITE-08","Nguyễn Văn Linh D7", "District 7","Mid",     "Kiosk",    28, 52,3,4,61,3,4,5200,13500,"Under Review"),
    ("SITE-09","Giga Mall Thu Duc",   "Thu Duc",   "Premium", "Standard", 65, 88,4,5,82,1,2,6800,17000,"Approved"),
    ("SITE-10","Coopmart Hoc Mon",    "Hoc Mon",   "Economy", "Kiosk",    25, 22,2,3,44,0,1,2100, 7500,"Under Review"),
    ("SITE-11","Trung Sơn D7",       "District 7","Mid",     "Standard", 52, 74,3,3,55,2,3,4300,11000,"Rejected"),
    ("SITE-12","Bình Dương Grand",   "Hoc Mon",   "Economy", "Standard", 58, 42,2,3,48,0,1,2800, 8000,"Under Review"),
]

def make_sites():
    rows = []
    for spec in SITE_SPECS:
        (sid, name, district, tier, stype, size, rent, vis, acc,
         ft_idx, comp_500m, own_1km, pop_500m, pop_1km, eval_status) = spec
        cluster_id, lat_c, lon_c = DISTRICT_MAP.get(district, ("CLU-G", 10.88, 106.61))
        lat = lat_c + RNG.uniform(-0.006, 0.006)
        lon = lon_c + RNG.uniform(-0.006, 0.006)
        capex_lo, capex_hi = CAPEX_RANGE[stype]
        capex = round(RNG.uniform(capex_lo, capex_hi))
        rev_lo, rev_hi = REV_BENCH[(stype, tier)]
        rev_fcst = round(RNG.uniform(rev_lo * 0.9, rev_hi * 0.95), 1)
        rtr = round(rent / rev_fcst * 100, 1)
        rows.append({
            "site_id": sid, "site_name": name, "district": district,
            "cluster_id": cluster_id, "tier": tier,
            "proposed_store_type": stype, "proposed_size_sqm": size,
            "latitude": round(lat,6), "longitude": round(lon,6),
            "proposed_monthly_rent_vnd_m": rent,
            "visibility_score": vis, "accessibility_score": acc,
            "foot_traffic_index": ft_idx,
            "nearby_competitors_500m": comp_500m, "own_stores_within_1km": own_1km,
            "population_500m": pop_500m, "population_1km": pop_1km,
            "revenue_forecast_vnd_m": rev_fcst,
            "projected_rent_to_revenue_pct": rtr,
            "capex_estimate_vnd_m": capex,
            "payback_months_estimate": round(capex / (rev_fcst * 0.18)),  # ~18% EBITDA margin
            "evaluation_status": eval_status,
        })
    return pd.DataFrame(rows)

sites = make_sites()
sites.to_csv("data/raw/candidate_sites.csv", index=False)
print(f"✓ candidate_sites.csv        {len(sites)} rows")

# ── COMPETITORS ───────────────────────────────────────────────────────────────
COMP_BRANDS = [
    ("Highlands Coffee",   "Premium", 0.40),
    ("The Coffee House",   "Mid",     0.25),
    ("Phúc Long",          "Mid",     0.20),
    ("Starbucks",          "Premium", 0.10),
    ("Cộng Cà Phê",        "Mid",     0.15),
    ("Trung Nguyên Legend","Economy", 0.20),
    ("Passio Coffee",      "Economy", 0.25),
    ("Milano Coffee",      "Economy", 0.15),
]

def make_competitors():
    rows = []
    cid = 1
    all_locs = (
        [(r["latitude"], r["longitude"], r["district"]) for _, r in stores.iterrows()] +
        [(r["latitude"], r["longitude"], r["district"]) for _, r in sites.iterrows()]
    )
    seen = set()
    for lat0, lon0, district in all_locs:
        n_comp = int(RNG.integers(2, 8))
        for _ in range(n_comp):
            brand, pricing, _ = COMP_BRANDS[int(RNG.integers(len(COMP_BRANDS)))]
            key = (round(lat0,3), round(lon0,3), brand)
            if key in seen:
                continue
            seen.add(key)
            dlat = RNG.uniform(-0.006, 0.006)
            dlon = RNG.uniform(-0.006, 0.006)
            dist_m = round(math.sqrt(dlat**2 + dlon**2) * 111_000)
            rows.append({
                "competitor_id": f"COMP-{cid:04d}", "brand": brand,
                "district": district, "pricing_tier": pricing,
                "latitude": round(lat0 + dlat, 6), "longitude": round(lon0 + dlon, 6),
                "distance_m": dist_m,
                "estimated_daily_customers": int(RNG.integers(80, 450)),
                "estimated_monthly_rev_vnd_m": round(RNG.uniform(80, 680), 1),
                "nearest_beanroute_store_id": None,  # can be joined via geo
            })
            cid += 1
    return pd.DataFrame(rows)

competitors = make_competitors()
competitors.to_csv("data/raw/competitors.csv", index=False)
print(f"✓ competitors.csv            {len(competitors)} rows")

# ── DEMOGRAPHICS BY DISTRICT ──────────────────────────────────────────────────
DEMO_ROWS = [
    ("District 1",  "CLU-A","Premium", 132000, 7.7,  17143, 35500, 78, 12, 10, 8, 3, 2, 0.6, 12),
    ("District 3",  "CLU-A","Premium",  90000, 4.9,  18367, 22000, 62,  8,  8, 6, 2, 2, 0.5,  8),
    ("District 4",  "CLU-C","Mid",      75000, 4.2,  17857, 14000, 45,  5,  5, 3, 2, 1, 0.4,  5),
    ("District 5",  "CLU-D","Economy",  168000,4.3,  39070, 20000, 52,  6,  6, 3, 1, 3, 0.3,  5),
    ("District 6",  "CLU-D","Economy",  215000,7.2,  29861, 16000, 38,  4,  4, 2, 1, 2, 0.3,  4),
    ("District 7",  "CLU-C","Mid",      256000,35.3,  7252, 30000, 55,  8,  7, 4, 2, 2, 1.2,  6),
    ("District 8",  "CLU-C","Mid",      193000,19.2,  9896, 14000, 38,  4,  4, 2, 1, 2, 0.8,  4),
    ("District 10", "CLU-D","Economy",  209000,5.7,  36667, 18000, 42,  5,  5, 2, 1, 2, 0.4,  5),
    ("Binh Thanh",  "CLU-B","Mid",      465000,20.7,  22464, 22000, 50,  7,  6, 4, 2, 2, 0.6,  6),
    ("Phu Nhuan",   "CLU-H","Mid",      172000,4.9,  35102, 20000, 55,  6,  5, 3, 2, 2, 0.5,  5),
    ("Tan Binh",    "CLU-H","Mid",      404000,22.4,  18036, 24000, 48,  8,  6, 4, 1, 3, 0.7,  6),
    ("Go Vap",      "CLU-B","Mid",      657000,19.7,  33350, 18000, 38,  5,  5, 3, 1, 2, 0.8,  5),
    ("District 2",  "CLU-E","Premium",  148000,50.0,   2960, 18000, 55,  6,  5, 3, 2, 1, 2.5,  4),
    ("Thu Duc",     "CLU-E","Premium",  943000,211.6,  4456, 16000, 42,  5,  6, 3, 1, 2, 1.5,  5),
    ("Linh Trung",  "CLU-F","Economy",  85000, 8.5,  10000, 12000, 28,  3,  8, 1, 0, 1, 1.0,  3),
    ("Hoc Mon",     "CLU-G","Economy",  400000,109.2,  3663,  8000, 18,  2,  2, 1, 0, 1, 5.0,  2),
]

demo = pd.DataFrame(DEMO_ROWS, columns=[
    "district","cluster_id","tier","population","area_sqkm","population_density",
    "daytime_population",
    "office_worker_pct","student_pct","residential_pct",
    "competitor_count_premium","competitor_count_mid","competitor_count_economy",
    "nearest_mrt_km","beanroute_store_count",
])
demo.to_csv("data/raw/demographics.csv", index=False)
print(f"✓ demographics.csv           {len(demo)} rows")

# ── RENTAL PROFILES ───────────────────────────────────────────────────────────
def make_rental_profiles():
    rows = []
    for district, (clu, lat, lon) in DISTRICT_MAP.items():
        tier = CLUSTER_TIER[clu]
        for stype in ["Kiosk","Standard","Flagship"]:
            lo, hi = RENT_BENCH[(stype, tier)]
            avg_r = round((lo + hi) / 2, 1)
            rows.append({
                "district": district, "cluster_id": clu, "tier": tier,
                "store_type": stype,
                "avg_rent_vnd_m": avg_r,
                "min_rent_vnd_m": lo, "max_rent_vnd_m": hi,
                "avg_rent_per_sqm_vnd_k": round(avg_r * 1000 / ((SIZE_RANGE[stype][0]+SIZE_RANGE[stype][1])/2), 1),
                "typical_lease_term_years": 3 if tier == "Economy" else 5,
                "avg_annual_rent_increase_pct": round(RNG.uniform(5, 12), 1),
                "target_rent_to_revenue_pct_good": 22 if tier=="Premium" else 25 if tier=="Mid" else 28,
                "target_rent_to_revenue_pct_max":  28 if tier=="Premium" else 32 if tier=="Mid" else 35,
            })
    return pd.DataFrame(rows)

rental = make_rental_profiles()
rental.to_csv("data/raw/rental_profiles.csv", index=False)
print(f"✓ rental_profiles.csv        {len(rental)} rows")

# ── CLUSTER SUMMARY (processed) ───────────────────────────────────────────────
active_stores = stores[stores["status"] == "Active"]
perf_2024 = perf[perf["year_month"].str.startswith("2024")]

cluster_rev = (
    perf_2024.merge(stores[["store_id","cluster_id"]], on="store_id")
    .groupby("cluster_id")["revenue_actual_vnd_m"].mean()
    .rename("avg_monthly_rev_vnd_m")
)
cluster_store_cnt = active_stores.groupby("cluster_id").size().rename("active_stores")

cluster_summary = (
    clusters.set_index("cluster_id")
    .join(cluster_rev)
    .join(cluster_store_cnt)
    .reset_index()
)
cluster_summary["market_saturation_pct"] = round(
    cluster_summary["active_stores"] / cluster_summary["store_target"] * 100, 1
)
cluster_summary["nso_slots_remaining"] = (
    cluster_summary["store_target"] - cluster_summary["active_stores"]
).clip(lower=0)
cluster_summary.to_csv("data/processed/cluster_summary.csv", index=False)
print(f"✓ cluster_summary.csv        {len(cluster_summary)} rows  [processed]")

# ── STORE KPI SNAPSHOT (processed) ───────────────────────────────────────────
latest_month = perf["year_month"].max()
kpi = (
    perf[perf["year_month"] == latest_month]
    .merge(stores[["store_id","store_name","store_type","cluster_id","cluster_tier",
                   "district","status","capex_vnd_m","monthly_rent_vnd_m"]], on="store_id")
)
kpi["performance_flag"] = kpi["variance_pct"].apply(
    lambda v: "Outperformer" if v > 10 else ("Underperformer" if v < -10 else "On Track")
)
kpi["rtr_flag"] = kpi["rent_to_revenue_pct"].apply(
    lambda r: "High Risk" if r > 35 else ("Watch" if r > 28 else "Healthy")
)
kpi.to_csv("data/processed/store_kpi_snapshot.csv", index=False)
print(f"✓ store_kpi_snapshot.csv     {len(kpi)} rows  [processed]")

clusters.to_csv("data/raw/clusters.csv", index=False)
print("\nData generation complete.")
print(f"  Stores            : {len(stores)}")
print(f"  Perf rows         : {len(perf)}")
print(f"  Candidate sites   : {len(sites)}")
print(f"  Competitors       : {len(competitors)}")
print(f"  Districts (demo)  : {len(demo)}")
print(f"  Rental profile rows: {len(rental)}")
