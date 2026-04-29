"""
Shared geospatial utility functions for trade area analysis.
"""
import math
import pandas as pd
import numpy as np
from typing import Tuple, List


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in km between two lat/lon points."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi  = math.radians(lat2 - lat1)
    dlam  = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def build_distance_matrix(df_a: pd.DataFrame, df_b: pd.DataFrame,
                           lat_col: str = "latitude", lon_col: str = "longitude",
                           id_col_a: str = "store_id", id_col_b: str = "store_id") -> pd.DataFrame:
    """
    Compute pairwise haversine distances (km) between all rows of df_a and df_b.
    Returns a tidy DataFrame with columns [id_a, id_b, distance_km].
    """
    rows = []
    for _, a in df_a.iterrows():
        for _, b in df_b.iterrows():
            if a[id_col_a] == b.get(id_col_b, None):
                continue
            dist = haversine_km(a[lat_col], a[lon_col], b[lat_col], b[lon_col])
            rows.append({
                "id_a": a[id_col_a],
                "id_b": b[id_col_b],
                "distance_km": round(dist, 4),
            })
    return pd.DataFrame(rows)


def count_within_radius(point_lat: float, point_lon: float,
                         candidates: pd.DataFrame,
                         radius_km: float,
                         lat_col: str = "latitude",
                         lon_col: str = "longitude") -> int:
    """Count rows in `candidates` within `radius_km` of the given point."""
    return sum(
        haversine_km(point_lat, point_lon, r[lat_col], r[lon_col]) <= radius_km
        for _, r in candidates.iterrows()
    )


def get_stores_within_radius(point_lat: float, point_lon: float,
                              stores: pd.DataFrame,
                              radius_km: float,
                              lat_col: str = "latitude",
                              lon_col: str = "longitude",
                              id_col: str = "store_id") -> pd.DataFrame:
    """Return subset of `stores` within `radius_km` with distance column appended."""
    results = []
    for _, row in stores.iterrows():
        d = haversine_km(point_lat, point_lon, row[lat_col], row[lon_col])
        if d <= radius_km:
            r = row.to_dict()
            r["distance_km"] = round(d, 4)
            results.append(r)
    if not results:
        return pd.DataFrame()
    return pd.DataFrame(results).sort_values("distance_km")


def detect_cannibalization(stores: pd.DataFrame,
                            threshold_km: float = 1.0) -> pd.DataFrame:
    """
    Identify pairs of own stores within `threshold_km` of each other.
    Only considers active stores. Returns DataFrame of at-risk pairs.
    """
    active = stores[stores["status"] == "Active"].copy()
    pairs = []
    ids = active["store_id"].tolist()
    lats = dict(zip(active["store_id"], active["latitude"]))
    lons = dict(zip(active["store_id"], active["longitude"]))
    names = dict(zip(active["store_id"], active["store_name"]))
    clusters = dict(zip(active["store_id"], active["cluster_id"]))

    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            d = haversine_km(lats[a], lons[a], lats[b], lons[b])
            if d <= threshold_km:
                pairs.append({
                    "store_a": a, "store_a_name": names[a],
                    "store_b": b, "store_b_name": names[b],
                    "cluster_id": clusters[a],
                    "distance_km": round(d, 4),
                    "risk_level": "High" if d < 0.5 else "Medium",
                })
    return pd.DataFrame(pairs).sort_values("distance_km") if pairs else pd.DataFrame()


def trade_area_coverage(stores: pd.DataFrame,
                         grid_lat: np.ndarray, grid_lon: np.ndarray,
                         radius_km: float = 1.0) -> np.ndarray:
    """
    Vectorised coverage mask: returns 1 where any active store covers the grid point.
    grid_lat, grid_lon are 2D meshgrid arrays.
    """
    active = stores[stores["status"] == "Active"]
    covered = np.zeros_like(grid_lat, dtype=bool)
    for _, row in active.iterrows():
        dlat = np.radians(grid_lat - row["latitude"])
        dlon = np.radians(grid_lon - row["longitude"])
        lat1 = math.radians(row["latitude"])
        lat2 = np.radians(grid_lat)
        a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
        d = 2 * 6371 * np.arcsin(np.sqrt(a))
        covered |= (d <= radius_km)
    return covered.astype(int)


def analog_similarity_score(candidate: dict, stores: pd.DataFrame,
                              feature_cols: List[str]) -> pd.DataFrame:
    """
    Score every store by cosine similarity to the candidate on `feature_cols`.
    Returns stores sorted by similarity descending.
    """
    from sklearn.preprocessing import MinMaxScaler
    feat_matrix = stores[feature_cols].copy().fillna(0)
    cand_vec = np.array([candidate.get(f, 0) for f in feature_cols], dtype=float)

    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(feat_matrix)
    cand_scaled = scaler.transform(cand_vec.reshape(1, -1))[0]

    dots = scaled @ cand_scaled
    norms = np.linalg.norm(scaled, axis=1) * np.linalg.norm(cand_scaled)
    norms = np.where(norms == 0, 1e-9, norms)
    scores = dots / norms

    result = stores.copy()
    result["analog_similarity"] = np.round(scores, 4)
    return result.sort_values("analog_similarity", ascending=False)
