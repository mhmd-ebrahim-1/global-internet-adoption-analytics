"""Bounded logistic S-curve forecasting, temporal holdout backtest, and master JSON builder."""

from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from src.analysis import run_analysis
from src.etl import DB_PATH, PROCESSED_DIR
from src.regions import SHORT_NAMES, WB_REGIONS


def logistic(t: np.ndarray, L: float, k: float, t0: float) -> np.ndarray:
    z = np.clip(-k * (t - t0), -60.0, 60.0)
    return L / (1.0 + np.exp(z))


def _fit_damped_trend(
    years: np.ndarray, vals: np.ndarray, forecast_years: np.ndarray
) -> tuple[np.ndarray, float, float, str]:
    """Bounded damped linear trend fallback clipped strictly to [0, 100]."""
    tail_n = min(len(years), 6)
    yt = years[-tail_n:]
    vt = vals[-tail_n:]
    if len(yt) >= 2 and (yt[-1] - yt[0]) > 0:
        slope = float(np.polyfit(yt, vt, 1)[0])
    else:
        slope = 0.0
    slope = float(np.clip(slope, -2.5, 4.0))
    phi = 0.85
    last_y = float(years[-1])
    last_v = float(vals[-1])
    preds = []
    for fy in forecast_years:
        h = int(fy - last_y)
        if h <= 0:
            preds.append(float(np.clip(last_v + slope * h, 0.0, 100.0)))
        else:
            damped_step = sum(phi**i for i in range(1, h + 1))
            preds.append(float(np.clip(last_v + slope * damped_step, 0.0, 100.0)))
    preds_arr = np.asarray(preds, dtype=float)
    # Estimate residual std from simple recent linear fit
    if len(yt) >= 3:
        fitted = np.clip(np.polyval(np.polyfit(yt, vt, 1), yt), 0.0, 100.0)
        resid_std = float(np.std(vt - fitted, ddof=1))
        ss_res = float(np.sum((vt - fitted) ** 2))
        ss_tot = float(np.sum((vt - np.mean(vt)) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-6 else 0.0
    else:
        resid_std = 3.0
        r2 = 0.0
    return preds_arr, max(resid_std, 1.5), float(np.clip(r2, 0.0, 1.0)), "damped_trend"


def fit_and_forecast_series(
    years: np.ndarray,
    vals: np.ndarray,
    forecast_years: np.ndarray,
) -> dict[str, Any]:
    years = np.asarray(years, dtype=float)
    vals = np.asarray(vals, dtype=float)
    forecast_years = np.asarray(forecast_years, dtype=float)

    if len(years) < 6 or (vals[-1] - vals[0]) < 1.0:
        preds, resid_std, r2, model = _fit_damped_trend(years, vals, forecast_years)
        horizon = np.maximum(forecast_years - years[-1], 1.0)
        band = 1.645 * resid_std * np.sqrt(1.0 + 0.12 * horizon)
        return {
            "preds": np.clip(preds, 0.0, 100.0),
            "lower": np.clip(preds - band, 0.0, 100.0),
            "upper": np.clip(preds + band, 0.0, 100.0),
            "r2": round(r2, 4),
            "resid_std": round(resid_std, 3),
            "model_used": model,
            "params": None,
        }

    L_low = float(np.clip(max(np.max(vals), vals[-1]), 50.0, 99.9))
    bounds_low = [L_low, 0.02, 1985.0]
    bounds_high = [100.0, 1.2, 2045.0]
    p0_L = float(np.clip(max(np.max(vals) + 4.0, 88.0), L_low, 100.0))
    p0_t0 = float(np.clip(np.median(years), 1995.0, 2030.0))
    best_popt = None
    best_r2 = -1e9
    best_resid_std = 3.0

    for k0 in [0.15, 0.25, 0.40]:
        try:
            popt, _ = curve_fit(
                logistic,
                years,
                vals,
                p0=[p0_L, k0, p0_t0],
                bounds=(bounds_low, bounds_high),
                maxfev=15000,
            )
            fitted = logistic(years, *popt)
            ss_res = float(np.sum((vals - fitted) ** 2))
            ss_tot = float(np.sum((vals - np.mean(vals)) ** 2))
            r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-6 else 0.0
            if r2 > best_r2:
                best_r2 = r2
                best_popt = popt
                best_resid_std = float(np.std(vals - fitted, ddof=1)) if len(vals) > 3 else 2.5
        except Exception:
            continue

    if best_popt is None or best_r2 < 0.70:
        preds, resid_std, r2, model = _fit_damped_trend(years, vals, forecast_years)
        horizon = np.maximum(forecast_years - years[-1], 1.0)
        band = 1.645 * resid_std * np.sqrt(1.0 + 0.12 * horizon)
        return {
            "preds": np.clip(preds, 0.0, 100.0),
            "lower": np.clip(preds - band, 0.0, 100.0),
            "upper": np.clip(preds + band, 0.0, 100.0),
            "r2": round(r2, 4),
            "resid_std": round(resid_std, 3),
            "model_used": model,
            "params": None,
        }

    preds = np.clip(logistic(forecast_years, *best_popt), 0.0, 100.0)
    horizon = np.maximum(forecast_years - years[-1], 1.0)
    band = 1.645 * max(best_resid_std, 1.0) * np.sqrt(1.0 + 0.10 * horizon)
    return {
        "preds": preds,
        "lower": np.clip(preds - band, 0.0, 100.0),
        "upper": np.clip(preds + band, 0.0, 100.0),
        "r2": round(float(best_r2), 4),
        "resid_std": round(float(best_resid_std), 3),
        "model_used": "logistic_s_curve",
        "params": {
            "L": round(float(best_popt[0]), 3),
            "k": round(float(best_popt[1]), 4),
            "t0": round(float(best_popt[2]), 2),
        },
    }


def run_holdout_backtest(df: pd.DataFrame) -> dict:
    """Train on year <= 2019, evaluate on actuals in 2020-2024."""
    log_errors = []
    lin_errors = []
    lin_over_100 = 0
    total_eval_pts = 0
    n_economies_tested = 0

    for code, g in df.groupby("country_code"):
        g = g.sort_values("year")
        train = g[g["year"] <= 2019]
        test = g[(g["year"] >= 2020) & (g["year"] <= 2024)]
        if len(train) < 10 or test.empty:
            continue
        if not ((train["year"] == 2019).any() and (test["year"] == 2024).any()):
            continue

        ty = train["year"].to_numpy()
        tv = train["internet_users_pct"].to_numpy()
        test_y = test["year"].to_numpy()
        test_v = test["internet_users_pct"].to_numpy()

        fc = fit_and_forecast_series(ty, tv, test_y)
        log_pred = fc["preds"]

        slope, intercept = np.polyfit(ty[-10:], tv[-10:], 1)
        lin_pred_raw = slope * test_y + intercept

        log_errors.extend((log_pred - test_v).tolist())
        lin_errors.extend((lin_pred_raw - test_v).tolist())
        lin_over_100 += int(np.sum(lin_pred_raw > 100.0))
        total_eval_pts += int(len(test_v))
        n_economies_tested += 1

    log_err = np.asarray(log_errors)
    lin_err = np.asarray(lin_errors)
    return {
        "train_period": "2000-2019",
        "test_period": "2020-2024",
        "n_economies_tested": n_economies_tested,
        "n_eval_points": total_eval_pts,
        "logistic": {
            "mae": round(float(np.mean(np.abs(log_err))), 3),
            "rmse": round(float(np.sqrt(np.mean(log_err ** 2))), 3),
            "pct_above_100": 0.0,
        },
        "linear_ols_10yr": {
            "mae": round(float(np.mean(np.abs(lin_err))), 3),
            "rmse": round(float(np.sqrt(np.mean(lin_err ** 2))), 3),
            "pct_above_100": round(float(lin_over_100 / max(total_eval_pts, 1) * 100.0), 2),
        },
    }


def sanitize_for_json(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def run_forecasting_and_build_summary(analysis_out: dict | None = None) -> dict:
    if analysis_out is None:
        analysis_out = run_analysis()

    df = pd.read_csv(PROCESSED_DIR / "internet_enriched.csv")
    reg_df = analysis_out["regional_trends_df"]
    clusters_df = analysis_out["clusters_df"]
    anomalies_df = analysis_out["anomalies_df"]

    fc_years = np.arange(2025, 2031)
    aggregate_rows = []
    agg_forecasts: dict[str, list[dict]] = {}

    # 1. Global (All & Balanced)
    ga_df = pd.DataFrame(analysis_out["global_annual"])
    for key, col in [("Global (All Reported)", "mean_all"), ("Global (Balanced Panel)", "mean_balanced")]:
        res = fit_and_forecast_series(ga_df["year"].to_numpy(), ga_df[col].to_numpy(), fc_years)
        entries = []
        for i, fy in enumerate(fc_years):
            rec = {
                "entity_type": "Global",
                "entity_name": key,
                "year": int(fy),
                "forecast_pct": round(float(res["preds"][i]), 2),
                "lower_90_pct": round(float(res["lower"][i]), 2),
                "upper_90_pct": round(float(res["upper"][i]), 2),
                "model_used": res["model_used"],
                "fit_r2": res["r2"],
            }
            aggregate_rows.append(rec)
            entries.append(rec)
        agg_forecasts[key] = entries

    # 2. All 7 Regions
    for reg in WB_REGIONS:
        sub = reg_df[reg_df["region"] == reg].sort_values("year")
        res = fit_and_forecast_series(sub["year"].to_numpy(), sub["mean_pct"].to_numpy(), fc_years)
        entries = []
        for i, fy in enumerate(fc_years):
            rec = {
                "entity_type": "Region",
                "entity_name": reg,
                "year": int(fy),
                "forecast_pct": round(float(res["preds"][i]), 2),
                "lower_90_pct": round(float(res["lower"][i]), 2),
                "upper_90_pct": round(float(res["upper"][i]), 2),
                "model_used": res["model_used"],
                "fit_r2": res["r2"],
            }
            aggregate_rows.append(rec)
            entries.append(rec)
        agg_forecasts[reg] = entries

    # 3. Arab World
    arab_df = pd.DataFrame(analysis_out["arab_annual"])
    res_arab = fit_and_forecast_series(arab_df["year"].to_numpy(), arab_df["mean_pct"].to_numpy(), fc_years)
    arab_entries = []
    for i, fy in enumerate(fc_years):
        rec = {
            "entity_type": "Spotlight",
            "entity_name": "Arab World",
            "year": int(fy),
            "forecast_pct": round(float(res_arab["preds"][i]), 2),
            "lower_90_pct": round(float(res_arab["lower"][i]), 2),
            "upper_90_pct": round(float(res_arab["upper"][i]), 2),
            "model_used": res_arab["model_used"],
            "fit_r2": res_arab["r2"],
        }
        aggregate_rows.append(rec)
        arab_entries.append(rec)
    agg_forecasts["Arab World"] = arab_entries

    # 4. Every individual economy (210 economies)
    country_fc_rows = []
    country_fc_meta = []
    for code, g in df.groupby("country_code"):
        g = g.sort_values("year")
        res = fit_and_forecast_series(g["year"].to_numpy(), g["internet_users_pct"].to_numpy(), fc_years)
        fc_2030 = round(float(res["preds"][-1]), 2)
        country_fc_meta.append(
            {
                "country_code": code,
                "forecast_2030_pct": fc_2030,
                "forecast_model": res["model_used"],
                "forecast_r2": res["r2"],
            }
        )
        for i, fy in enumerate(fc_years):
            rec = {
                "country_code": code,
                "year": int(fy),
                "forecast_pct": round(float(res["preds"][i]), 2),
                "lower_90_pct": round(float(res["lower"][i]), 2),
                "upper_90_pct": round(float(res["upper"][i]), 2),
                "model_used": res["model_used"],
            }
            country_fc_rows.append(rec)

    country_fc_df = pd.DataFrame(country_fc_rows)
    country_fc_df.to_csv(PROCESSED_DIR / "forecasts_countries_2025_2030.csv", index=False)

    agg_fc_df = pd.DataFrame(aggregate_rows)
    agg_fc_df.to_csv(PROCESSED_DIR / "forecasts_2025_2030.csv", index=False)

    # Build enriched country_summary.csv (single source of truth for Excel, Power BI, HTML)
    piv = df.pivot(index="country_code", columns="year", values="internet_users_pct")
    stats_c = df.groupby("country_code").agg(
        first_year=("year", "min"),
        latest_year=("year", "max"),
        years_reported=("year", "count"),
    )
    stats_c["missing_years_count"] = 25 - stats_c["years_reported"]
    stats_c["completeness_pct"] = (stats_c["years_reported"] / 25.0 * 100.0).round(1)

    latest_rows = df.sort_values("year").groupby("country_code").tail(1)
    cs = (
        latest_rows[
            [
                "country_code",
                "country",
                "country_short",
                "region",
                "is_arab_world",
                "arab_world_label",
                "arab_subregion",
                "balanced_panel",
                "year",
                "internet_users_pct",
                "adoption_tier",
            ]
        ]
        .rename(
            columns={
                "year": "latest_year",
                "internet_users_pct": "latest_pct",
                "adoption_tier": "adoption_tier_latest",
            }
        )
        .merge(stats_c[["first_year", "years_reported", "missing_years_count", "completeness_pct"]].reset_index(), on="country_code")
        .merge(clusters_df, on="country_code", how="left")
        .merge(pd.DataFrame(country_fc_meta), on="country_code", how="left")
    )

    for yr, col_name in [
        (2000, "baseline_2000_pct"),
        (2010, "val_2010_pct"),
        (2017, "val_2017_pct"),
        (2019, "val_2019_pct"),
        (2021, "val_2021_pct"),
    ]:
        cs[col_name] = cs["country_code"].map(piv[yr]).round(2) if yr in piv.columns else np.nan

    cs["latest_pct"] = cs["latest_pct"].round(2)
    cs["total_gain_pp"] = (cs["latest_pct"] - cs["baseline_2000_pct"]).round(2)
    cs["covid_velocity_pp_yr"] = ((cs["val_2021_pct"] - cs["val_2019_pct"]) / 2.0).round(2)
    cs["pre_covid_velocity_pp_yr"] = ((cs["val_2019_pct"] - cs["val_2017_pct"]) / 2.0).round(2)
    cs["is_stale"] = (cs["latest_year"] < 2024).astype(int)
    cs["balanced_panel_label"] = np.where(cs["balanced_panel"] == 1, "Balanced Panel", "Partial History")

    ordered_cols = [
        "country_code", "country", "country_short", "region",
        "is_arab_world", "arab_world_label", "arab_subregion",
        "balanced_panel", "balanced_panel_label", "is_stale",
        "first_year", "latest_year", "years_reported", "missing_years_count", "completeness_pct",
        "baseline_2000_pct", "val_2010_pct", "val_2017_pct", "val_2019_pct", "val_2021_pct",
        "latest_pct", "total_gain_pp", "covid_velocity_pp_yr", "pre_covid_velocity_pp_yr",
        "adoption_tier_latest", "archetype",
        "forecast_2030_pct", "forecast_model", "forecast_r2",
    ]
    cs = cs[ordered_cols].sort_values("latest_pct", ascending=False).reset_index(drop=True)
    cs.to_csv(PROCESSED_DIR / "country_summary.csv", index=False)

    # Update SQLite warehouse with enriched dim_country, fact_forecasts_2030, and fact_anomalies
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("DELETE FROM fact_anomalies;")
        conn.execute("DELETE FROM fact_forecasts_2030;")
        conn.execute("DELETE FROM dim_country;")
        conn.execute("PRAGMA foreign_keys = ON;")

        dim_cols = [
            "country_code", "country", "country_short", "region",
            "is_arab_world", "arab_world_label", "arab_subregion", "balanced_panel",
            "first_year", "latest_year", "years_reported", "missing_years_count",
            "completeness_pct", "baseline_2000_pct", "val_2010_pct", "val_2017_pct",
            "val_2019_pct", "val_2021_pct", "latest_pct", "total_gain_pp",
            "covid_velocity_pp_yr", "pre_covid_velocity_pp_yr",
            "adoption_tier_latest", "archetype", "forecast_2030_pct",
            "forecast_model", "forecast_r2",
        ]
        cs[dim_cols].to_sql("dim_country", conn, if_exists="append", index=False)
        country_fc_df.to_sql("fact_forecasts_2030", conn, if_exists="append", index=False)
        anomalies_df[
            ["country_code", "year", "prev_pct", "curr_pct", "yoy_change_pp", "anomaly_type", "severity"]
        ].to_sql("fact_anomalies", conn, if_exists="append", index=False)
        conn.commit()

    # Run holdout backtest
    backtest = run_holdout_backtest(df)

    # Build curated regional series dict for HTML dashboard
    regional_series: dict[str, list[dict]] = {}
    for reg in WB_REGIONS:
        sub = reg_df[reg_df["region"] == reg].sort_values("year")
        regional_series[reg] = [
            {
                "year": int(r["year"]),
                "mean": round(float(r["mean_pct"]), 2),
                "median": round(float(r["median_pct"]), 2),
                "balanced_mean": None if pd.isna(r["balanced_mean_pct"]) else round(float(r["balanced_mean_pct"]), 2),
                "n": int(r["n_countries"]),
            }
            for _, r in sub.iterrows()
        ]

    # Yearly country map matrix for choropleth scrubber: {year: [[code, pct], ...]}
    map_by_year = {}
    for yr, g in df.groupby("year"):
        map_by_year[str(int(yr))] = [
            [r["country_code"], round(float(r["internet_users_pct"]), 2)]
            for _, r in g.iterrows()
        ]

    # Compact per-country time series (actual + forecast) for comparator
    country_series: dict[str, dict] = {}
    fc_grouped = {k: v for k, v in country_fc_df.groupby("country_code")}
    for code, g in df.groupby("country_code"):
        g = g.sort_values("year")
        fc_g = fc_grouped[code].sort_values("year")
        country_series[code] = {
            "years": [int(y) for y in g["year"].tolist()],
            "values": [round(float(v), 2) for v in g["internet_users_pct"].tolist()],
            "fc_years": [int(y) for y in fc_g["year"].tolist()],
            "fc_values": [round(float(v), 2) for v in fc_g["forecast_pct"].tolist()],
            "fc_low": [round(float(v), 2) for v in fc_g["lower_90_pct"].tolist()],
            "fc_high": [round(float(v), 2) for v in fc_g["upper_90_pct"].tolist()],
        }

    # Global KPIs
    g_2000 = analysis_out["global_annual"][0]
    g_2024 = analysis_out["global_annual"][-1]
    model_counts = cs["forecast_model"].value_counts().to_dict()
    valid_gains = cs["total_gain_pp"].dropna()

    summary = {
        "metadata": {
            "indicator": "IT.NET.USER.ZS",
            "source": "World Bank World Development Indicators (WDI)",
            "unit": "% of population using the Internet",
            "weighting_note": "All cross-country averages and medians are unweighted (one vote per economy).",
            "rows_raw": int(len(df)),
            "unique_economies": int(cs["country_code"].nunique()),
            "year_min": int(df["year"].min()),
            "year_max": int(df["year"].max()),
            "balanced_panel_count": int(cs["balanced_panel"].sum()),
            "latest_2024_count": int((cs["latest_year"] == 2024).sum()),
            "stale_economies_count": int(cs["is_stale"].sum()),
            "overall_completeness_pct": round(len(df) / (cs["country_code"].nunique() * 25.0) * 100.0, 2),
            "arab_world_count": int(cs["is_arab_world"].sum()),
            "logistic_model_count": int(model_counts.get("logistic_s_curve", 0)),
            "damped_trend_count": int(model_counts.get("damped_trend", 0)),
        },
        "kpis": {
            "mean_2000_pct": g_2000["mean_all"],
            "median_2000_pct": g_2000["median_all"],
            "mean_2024_pct": g_2024["mean_all"],
            "median_2024_pct": g_2024["median_all"],
            "balanced_mean_2024_pct": g_2024["mean_balanced"],
            "median_25yr_gain_pp": round(float(valid_gains.median()), 2),
            "mean_25yr_gain_pp": round(float(valid_gains.mean()), 2),
            "p90_p10_gap_2000": g_2000["p90_p10_gap"],
            "p90_p10_gap_2024": g_2024["p90_p10_gap"],
            "gini_2000": g_2000["gini_all"],
            "gini_2024": g_2024["gini_all"],
            "forecast_2030_global_mean": agg_forecasts["Global (All Reported)"][-1]["forecast_pct"],
            "forecast_2030_arab_mean": agg_forecasts["Arab World"][-1]["forecast_pct"],
            "forecast_2030_egypt": float(cs.loc[cs["country_code"] == "EGY", "forecast_2030_pct"].iloc[0]),
            "latest_egypt": float(cs.loc[cs["country_code"] == "EGY", "latest_pct"].iloc[0]),
        },
        "global_annual": analysis_out["global_annual"],
        "arab_annual": analysis_out["arab_annual"],
        "regional_series": regional_series,
        "beta_convergence": analysis_out["beta_convergence"],
        "hypothesis_tests": analysis_out["hypothesis_tests"],
        "cluster_info": analysis_out["cluster_info"],
        "backtest": backtest,
        "aggregate_forecasts": agg_forecasts,
        "top_10_latest": cs.head(10)[
            ["country_code", "country_short", "region", "latest_year", "latest_pct"]
        ].to_dict(orient="records"),
        "bottom_10_latest": cs.tail(10).sort_values("latest_pct")[
            ["country_code", "country_short", "region", "latest_year", "latest_pct"]
        ].to_dict(orient="records"),
        "top_12_gainers": cs.dropna(subset=["total_gain_pp"]).sort_values("total_gain_pp", ascending=False).head(12)[
            ["country_code", "country_short", "region", "baseline_2000_pct", "latest_pct", "total_gain_pp"]
        ].to_dict(orient="records"),
        "anomalies_sample": anomalies_df.head(30).to_dict(orient="records"),
        "anomalies_count": int(len(anomalies_df)),
        "drops_count": int((anomalies_df["anomaly_type"].str.startswith("Sharp Drop")).sum()),
        "jumps_count": int((anomalies_df["anomaly_type"].str.startswith("Structural Jump")).sum()),
        "countries": cs.to_dict(orient="records"),
        "map_by_year": map_by_year,
        "country_series": country_series,
    }

    clean_summary = sanitize_for_json(summary)
    out_path = PROCESSED_DIR / "analytics_summary.json"
    out_path.write_text(json.dumps(clean_summary, indent=2, allow_nan=False), encoding="utf-8")

    print(
        f"[FORECAST] Global 2030={clean_summary['kpis']['forecast_2030_global_mean']}% | "
        f"Backtest Logistic RMSE={backtest['logistic']['rmse']} vs Linear RMSE={backtest['linear_ols_10yr']['rmse']} "
        f"(Linear >100%={backtest['linear_ols_10yr']['pct_above_100']}%) | "
        f"Models: logistic={model_counts.get('logistic_s_curve',0)}, damped={model_counts.get('damped_trend',0)}"
    )
    return clean_summary


if __name__ == "__main__":
    run_forecasting_and_build_summary()
