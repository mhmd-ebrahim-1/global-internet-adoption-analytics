"""Statistical analysis: convergence, hypothesis tests, anomaly detection, and K-Means clustering."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.regions import WB_REGIONS

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"


def gini_coefficient(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0 or np.all(arr == 0):
        return 0.0
    arr = np.sort(np.clip(arr, 0.0, None))
    n = arr.size
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr) / (n * np.sum(arr))) - (n + 1.0) / n)


def _compute_global_annual(df: pd.DataFrame) -> list[dict]:
    records = []
    for year, g in df.groupby("year"):
        vals = g["internet_users_pct"].to_numpy()
        bal = g.loc[g["balanced_panel"] == 1, "internet_users_pct"].to_numpy()
        p10, p25, p50, p75, p90 = np.percentile(vals, [10, 25, 50, 75, 90])
        records.append(
            {
                "year": int(year),
                "n_all": int(len(vals)),
                "mean_all": round(float(np.mean(vals)), 3),
                "median_all": round(float(p50), 3),
                "std_all": round(float(np.std(vals, ddof=1)), 3),
                "p10_all": round(float(p10), 3),
                "p25_all": round(float(p25), 3),
                "p75_all": round(float(p75), 3),
                "p90_all": round(float(p90), 3),
                "iqr_all": round(float(p75 - p25), 3),
                "p90_p10_gap": round(float(p90 - p10), 3),
                "gini_all": round(gini_coefficient(vals), 4),
                "n_balanced": int(len(bal)),
                "mean_balanced": round(float(np.mean(bal)), 3) if len(bal) else None,
                "median_balanced": round(float(np.median(bal)), 3) if len(bal) else None,
                "std_balanced": round(float(np.std(bal, ddof=1)), 3) if len(bal) > 1 else None,
                "gini_balanced": round(gini_coefficient(bal), 4) if len(bal) else None,
            }
        )
    return records


def _compute_regional_trends(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (region, year), g in df.groupby(["region", "year"]):
        vals = g["internet_users_pct"].to_numpy()
        bal = g.loc[g["balanced_panel"] == 1, "internet_users_pct"].to_numpy()
        rows.append(
            {
                "region": region,
                "year": int(year),
                "n_countries": int(len(vals)),
                "mean_pct": round(float(np.mean(vals)), 3),
                "median_pct": round(float(np.median(vals)), 3),
                "p25_pct": round(float(np.percentile(vals, 25)), 3),
                "p75_pct": round(float(np.percentile(vals, 75)), 3),
                "min_pct": round(float(np.min(vals)), 3),
                "max_pct": round(float(np.max(vals)), 3),
                "balanced_mean_pct": round(float(np.mean(bal)), 3) if len(bal) else np.nan,
            }
        )
    reg_df = pd.DataFrame(rows).sort_values(["region", "year"]).reset_index(drop=True)
    reg_df.to_csv(PROCESSED_DIR / "regional_trends.csv", index=False)
    return reg_df


def _compute_beta_convergence(df: pd.DataFrame) -> dict:
    piv = df.pivot(index="country_code", columns="year", values="internet_users_pct")
    meta = df[["country_code", "country_short", "region"]].drop_duplicates().set_index("country_code")

    out = {}
    for label, start_yr, end_yr in [("2000_2024", 2000, 2024), ("2010_2024", 2010, 2024)]:
        sub = piv[[start_yr, end_yr]].dropna()
        x = sub[start_yr].to_numpy()
        y = (sub[end_yr] - sub[start_yr]).to_numpy()
        res = stats.linregress(x, y)
        points = []
        if label == "2000_2024":
            for code in sub.index:
                points.append(
                    {
                        "country_code": code,
                        "country_short": str(meta.loc[code, "country_short"]),
                        "region": str(meta.loc[code, "region"]),
                        "baseline_pct": round(float(sub.loc[code, start_yr]), 2),
                        "end_pct": round(float(sub.loc[code, end_yr]), 2),
                        "gain_pp": round(float(sub.loc[code, end_yr] - sub.loc[code, start_yr]), 2),
                    }
                )
        out[label] = {
            "n_countries": int(len(sub)),
            "start_year": start_yr,
            "end_year": end_yr,
            "slope": round(float(res.slope), 4),
            "intercept": round(float(res.intercept), 4),
            "r_value": round(float(res.rvalue), 4),
            "r_squared": round(float(res.rvalue ** 2), 4),
            "p_value": float(res.pvalue),
            "std_err": round(float(res.stderr), 4),
            "points": points,
        }
    return out


def _compute_hypothesis_tests(df: pd.DataFrame) -> dict:
    # 1. Kruskal-Wallis across the 7 World Bank regions on latest adoption
    latest = df.sort_values("year").groupby("country_code").tail(1)
    groups = [
        latest.loc[latest["region"] == reg, "internet_users_pct"].to_numpy()
        for reg in WB_REGIONS
        if len(latest.loc[latest["region"] == reg]) > 0
    ]
    h_stat, kw_p = stats.kruskal(*groups)
    n_total = sum(len(g) for g in groups)
    k = len(groups)
    epsilon_sq = float((h_stat - k + 1) / (n_total - k)) if n_total > k else 0.0

    # Also test specifically on 2024 slice for robustness
    s2024 = df[df["year"] == 2024]
    groups_24 = [
        s2024.loc[s2024["region"] == reg, "internet_users_pct"].to_numpy()
        for reg in WB_REGIONS
        if len(s2024.loc[s2024["region"] == reg]) > 0
    ]
    h24, p24 = stats.kruskal(*groups_24)

    # 2. Paired Wilcoxon: COVID velocity (2019->2021) vs pre-COVID velocity (2017->2019)
    piv = df.pivot(index="country_code", columns="year", values="internet_users_pct")
    sub = piv[[2017, 2019, 2021]].dropna()
    pre_vel = ((sub[2019] - sub[2017]) / 2.0).to_numpy()
    covid_vel = ((sub[2021] - sub[2019]) / 2.0).to_numpy()
    diff = covid_vel - pre_vel
    w_stat, w_p = stats.wilcoxon(covid_vel, pre_vel, alternative="two-sided")

    return {
        "kruskal_wallis_regions": {
            "latest_all_economies": {
                "n_countries": int(n_total),
                "k_regions": int(k),
                "h_statistic": round(float(h_stat), 3),
                "p_value": float(kw_p),
                "epsilon_squared": round(max(0.0, epsilon_sq), 4),
            },
            "year_2024_only": {
                "n_countries": int(len(s2024)),
                "h_statistic": round(float(h24), 3),
                "p_value": float(p24),
            },
        },
        "wilcoxon_covid_acceleration": {
            "n_countries": int(len(sub)),
            "pre_covid_median_pp_yr": round(float(np.median(pre_vel)), 3),
            "covid_median_pp_yr": round(float(np.median(covid_vel)), 3),
            "pre_covid_mean_pp_yr": round(float(np.mean(pre_vel)), 3),
            "covid_mean_pp_yr": round(float(np.mean(covid_vel)), 3),
            "median_diff_pp_yr": round(float(np.median(diff)), 3),
            "pct_accelerated": round(float(np.mean(diff > 0) * 100.0), 1),
            "w_statistic": round(float(w_stat), 1),
            "p_value": float(w_p),
        },
    }


def _detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    valid = df.dropna(subset=["yoy_change_pp"]).copy()
    valid["prev_pct"] = (valid["internet_users_pct"] - valid["yoy_change_pp"]).round(4)

    drops = valid[valid["yoy_change_pp"] <= -5.0].copy()
    drops["anomaly_type"] = "Sharp Drop (<= -5pp)"
    drops["severity"] = np.where(drops["yoy_change_pp"] <= -10.0, "High", "Moderate")

    jumps = valid[valid["yoy_change_pp"] >= 15.0].copy()
    jumps["anomaly_type"] = "Structural Jump (>= +15pp)"
    jumps["severity"] = np.where(jumps["yoy_change_pp"] >= 25.0, "High", "Moderate")

    anom = pd.concat([drops, jumps], ignore_index=True)
    anom = anom.rename(columns={"internet_users_pct": "curr_pct"})[
        [
            "country_code",
            "country",
            "country_short",
            "region",
            "year",
            "prev_pct",
            "curr_pct",
            "yoy_change_pp",
            "anomaly_type",
            "severity",
        ]
    ].sort_values("yoy_change_pp")
    anom.to_csv(PROCESSED_DIR / "anomalies_drops.csv", index=False)
    return anom


def _run_clustering(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    # Build trajectory features for countries spanning early (2000-04), mid (2010-14), recent (2020-24)
    feat_rows = []
    for code, g in df.groupby("country_code"):
        g = g.sort_values("year")
        early = g[(g["year"] >= 2000) & (g["year"] <= 2004)]["internet_users_pct"]
        mid = g[(g["year"] >= 2010) & (g["year"] <= 2014)]["internet_users_pct"]
        recent = g[(g["year"] >= 2020) & (g["year"] <= 2024)]["internet_users_pct"]
        if early.empty or mid.empty or recent.empty:
            continue
        # Max 5-year rolling velocity (pp/yr) over actual available year pairs
        yrs = g["year"].to_numpy()
        vals = g["internet_users_pct"].to_numpy()
        max_vel = 0.0
        for i in range(len(yrs)):
            for j in range(i + 1, len(yrs)):
                dt = yrs[j] - yrs[i]
                if 4 <= dt <= 6:
                    vel = (vals[j] - vals[i]) / dt
                    if vel > max_vel:
                        max_vel = vel
        early_v = float(early.mean())
        mid_v = float(mid.mean())
        latest_v = float(g.iloc[-1]["internet_users_pct"])
        feat_rows.append(
            {
                "country_code": code,
                "early_pct": early_v,
                "mid_pct": mid_v,
                "latest_pct": latest_v,
                "total_gain_pp": latest_v - early_v,
                "max_5yr_velocity": max_vel,
            }
        )

    feat_df = pd.DataFrame(feat_rows)
    feature_cols = ["early_pct", "mid_pct", "latest_pct", "total_gain_pp", "max_5yr_velocity"]
    scaler = StandardScaler()
    X = scaler.fit_transform(feat_df[feature_cols])

    sil_scores = {}
    for k in [3, 4, 5, 6]:
        km_k = KMeans(n_clusters=k, n_init=25, random_state=42)
        labels_k = km_k.fit_predict(X)
        sil_scores[str(k)] = round(float(silhouette_score(X, labels_k)), 4)

    km = KMeans(n_clusters=4, n_init=30, random_state=42)
    feat_df["raw_cluster"] = km.fit_predict(X)

    # Deterministically name the 4 clusters based on centroid profiles:
    # 1. Highest early_pct -> Digital Pioneers
    # 2. Lowest latest_pct -> Persistently Underserved
    # 3. Remaining two: higher total_gain_pp / latest_pct -> Rapid Leapfroggers, other -> Steady Convergers
    summary = feat_df.groupby("raw_cluster")[feature_cols].mean()
    pioneer_id = int(summary["early_pct"].idxmax())
    rem = [i for i in summary.index if i != pioneer_id]
    underserved_id = int(summary.loc[rem, "latest_pct"].idxmin())
    rem2 = [i for i in rem if i != underserved_id]
    if summary.loc[rem2[0], "latest_pct"] >= summary.loc[rem2[1], "latest_pct"]:
        leap_id, steady_id = int(rem2[0]), int(rem2[1])
    else:
        leap_id, steady_id = int(rem2[1]), int(rem2[0])

    label_map = {
        pioneer_id: "Digital Pioneers",
        leap_id: "Rapid Leapfroggers",
        steady_id: "Steady Convergers",
        underserved_id: "Persistently Underserved",
    }
    feat_df["archetype"] = feat_df["raw_cluster"].map(label_map)

    all_codes = pd.DataFrame({"country_code": df["country_code"].unique()})
    assign_df = all_codes.merge(
        feat_df[["country_code", "archetype"]], on="country_code", how="left"
    )
    assign_df["archetype"] = assign_df["archetype"].fillna("Insufficient History")

    # Compute cluster profiles & annual curves
    ordered_labels = [
        "Digital Pioneers",
        "Rapid Leapfroggers",
        "Steady Convergers",
        "Persistently Underserved",
    ]
    profiles = []
    merged = df.merge(assign_df, on="country_code", how="left")
    for lbl in ordered_labels:
        sub_f = feat_df[feat_df["archetype"] == lbl]
        reg_mix = (
            merged.loc[merged["archetype"] == lbl, ["country_code", "region"]]
            .drop_duplicates()["region"]
            .value_counts()
            .to_dict()
        )
        profiles.append(
            {
                "archetype": lbl,
                "n_countries": int(len(sub_f)),
                "early_mean_pct": round(float(sub_f["early_pct"].mean()), 2),
                "mid_mean_pct": round(float(sub_f["mid_pct"].mean()), 2),
                "latest_mean_pct": round(float(sub_f["latest_pct"].mean()), 2),
                "mean_gain_pp": round(float(sub_f["total_gain_pp"].mean()), 2),
                "mean_max_velocity": round(float(sub_f["max_5yr_velocity"].mean()), 2),
                "regional_counts": reg_mix,
            }
        )

    insufficient_n = int((assign_df["archetype"] == "Insufficient History").sum())
    curves = {}
    for lbl in ordered_labels:
        sub_m = merged[merged["archetype"] == lbl]
        c_rows = []
        for yr, yg in sub_m.groupby("year"):
            vals = yg["internet_users_pct"].to_numpy()
            c_rows.append(
                {
                    "year": int(yr),
                    "mean": round(float(np.mean(vals)), 2),
                    "p25": round(float(np.percentile(vals, 25)), 2),
                    "p75": round(float(np.percentile(vals, 75)), 2),
                }
            )
        curves[lbl] = c_rows

    cluster_info = {
        "n_clustered": int(len(feat_df)),
        "n_insufficient_history": insufficient_n,
        "selected_k": 4,
        "silhouette_scores": sil_scores,
        "profiles": profiles,
        "curves": curves,
    }
    return assign_df, cluster_info


def run_analysis() -> dict:
    df = pd.read_csv(PROCESSED_DIR / "internet_enriched.csv")
    global_annual = _compute_global_annual(df)
    reg_df = _compute_regional_trends(df)
    beta = _compute_beta_convergence(df)
    tests = _compute_hypothesis_tests(df)
    anomalies = _detect_anomalies(df)
    clusters_df, cluster_info = _run_clustering(df)

    arab_annual = []
    arab_df = df[df["is_arab_world"] == 1]
    for yr, g in arab_df.groupby("year"):
        vals = g["internet_users_pct"].to_numpy()
        arab_annual.append(
            {
                "year": int(yr),
                "n_countries": int(len(vals)),
                "mean_pct": round(float(np.mean(vals)), 3),
                "median_pct": round(float(np.median(vals)), 3),
            }
        )

    print(
        f"[ANALYSIS] Global 2024 unweighted mean={global_annual[-1]['mean_all']:.2f}% "
        f"(median={global_annual[-1]['median_all']:.2f}%) | "
        f"KW p={tests['kruskal_wallis_regions']['latest_all_economies']['p_value']:.2e} | "
        f"Wilcoxon p={tests['wilcoxon_covid_acceleration']['p_value']:.2e} | "
        f"Anomalies={len(anomalies)} | Silhouette(k=4)={cluster_info['silhouette_scores']['4']}"
    )
    return {
        "global_annual": global_annual,
        "regional_trends_df": reg_df,
        "arab_annual": arab_annual,
        "beta_convergence": beta,
        "hypothesis_tests": tests,
        "anomalies_df": anomalies,
        "clusters_df": clusters_df,
        "cluster_info": cluster_info,
    }


if __name__ == "__main__":
    run_analysis()
