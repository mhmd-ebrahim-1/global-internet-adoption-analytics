"""ETL pipeline: validate raw CSV, enrich with regional metadata, and build SQLite warehouse."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from src.regions import (
    ARAB_WORLD_CODES,
    REGION_MAP,
    SHORT_NAMES,
    get_arab_subregion,
    validate_coverage,
)

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "wb-internet-filtered.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "warehouse.db"
SCHEMA_SQL = ROOT / "sql" / "warehouse_schema.sql"
QUERIES_SQL = ROOT / "sql" / "analytical_queries.sql"


def assign_tier(pct: float) -> str:
    if pct < 20.0:
        return "Nascent (<20%)"
    if pct < 50.0:
        return "Emerging (20-50%)"
    if pct < 80.0:
        return "Advancing (50-80%)"
    return "Mature (>=80%)"


def build_dim_year() -> pd.DataFrame:
    rows = []
    for y in range(2000, 2031):
        decade = f"{(y // 10) * 10}s"
        if y <= 2009:
            era = "2000-2009 Early Web"
        elif y <= 2019:
            era = "2010-2019 Mobile Era"
        elif y <= 2021:
            era = "2020-2021 COVID-19"
        elif y <= 2024:
            era = "2022-2024 Post-COVID"
        else:
            era = "2025-2030 Forecast"
        is_fc = 1 if y >= 2025 else 0
        rows.append(
            {
                "year": y,
                "date_key": f"{y}-01-01",
                "decade": decade,
                "era": era,
                "is_forecast_year": is_fc,
                "period_type": "Forecast" if is_fc else "Actual",
            }
        )
    return pd.DataFrame(rows)


def run_etl() -> dict:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(
        RAW_CSV,
        dtype={
            "country_code": str,
            "country": str,
            "year": int,
            "internet_users_pct": float,
        },
    )

    # Strict validation at ingestion boundary
    expected_cols = ["country_code", "country", "year", "internet_users_pct"]
    if list(df.columns) != expected_cols:
        raise ValueError(f"Unexpected columns: {list(df.columns)}")
    if df.isna().any().any():
        raise ValueError(f"Nulls detected:\n{df.isna().sum()}")
    if df.duplicated(["country_code", "year"]).sum() > 0:
        raise ValueError("Duplicate (country_code, year) rows found")
    if ((df["internet_users_pct"] < 0) | (df["internet_users_pct"] > 100)).any():
        raise ValueError("Values outside [0, 100] detected")

    validate_coverage(df["country_code"].unique())

    df = df.sort_values(["country_code", "year"]).reset_index(drop=True)
    df["country_short"] = df["country"].map(lambda x: SHORT_NAMES.get(x, x))
    df["region"] = df["country_code"].map(REGION_MAP)
    df["is_arab_world"] = df["country_code"].isin(ARAB_WORLD_CODES).astype(int)
    df["arab_world_label"] = np.where(df["is_arab_world"] == 1, "Arab World", "Non-Arab")
    df["arab_subregion"] = df["country_code"].map(get_arab_subregion)

    # YoY change strictly on consecutive years (never across missing-year gaps)
    prev_year = df.groupby("country_code")["year"].shift(1)
    prev_val = df.groupby("country_code")["internet_users_pct"].shift(1)
    df["yoy_change_pp"] = np.where(
        (df["year"] - prev_year) == 1,
        (df["internet_users_pct"] - prev_val).round(4),
        np.nan,
    )

    # Trailing 3-year rolling mean within country (min_periods=1)
    df["rolling_3yr_mean"] = (
        df.groupby("country_code")["internet_users_pct"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(4)
    )
    df["adoption_tier"] = df["internet_users_pct"].map(assign_tier)

    # Balanced panel flag: has 2000 AND 2024 AND >= 20 total observations
    stats = df.groupby("country_code").agg(
        first_year=("year", "min"),
        latest_year=("year", "max"),
        years_reported=("year", "count"),
        has_2000=("year", lambda s: int((s == 2000).any())),
        has_2024=("year", lambda s: int((s == 2024).any())),
    )
    stats["balanced_panel"] = (
        (stats["has_2000"] == 1)
        & (stats["has_2024"] == 1)
        & (stats["years_reported"] >= 20)
    ).astype(int)
    stats["missing_years_count"] = 25 - stats["years_reported"]
    stats["completeness_pct"] = (stats["years_reported"] / 25.0 * 100.0).round(1)

    df = df.merge(
        stats[["balanced_panel", "years_reported", "completeness_pct"]],
        on="country_code",
        how="left",
    )

    enriched_path = PROCESSED_DIR / "internet_enriched.csv"
    df.to_csv(enriched_path, index=False)

    dim_year_df = build_dim_year()
    dim_year_path = PROCESSED_DIR / "dim_year.csv"
    dim_year_df.to_csv(dim_year_path, index=False)

    # Build initial dim_country for warehouse (forecast/cluster columns enriched later)
    latest_rows = df.sort_values("year").groupby("country_code").tail(1)
    piv = df.pivot(index="country_code", columns="year", values="internet_users_pct")

    def _get_yr(yr: int) -> pd.Series:
        return piv[yr] if yr in piv.columns else pd.Series(np.nan, index=piv.index)

    dim_country = (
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
        .merge(
            stats[
                [
                    "first_year",
                    "years_reported",
                    "missing_years_count",
                    "completeness_pct",
                ]
            ].reset_index(),
            on="country_code",
            how="left",
        )
    )
    dim_country["baseline_2000_pct"] = dim_country["country_code"].map(_get_yr(2000))
    dim_country["val_2010_pct"] = dim_country["country_code"].map(_get_yr(2010))
    dim_country["val_2017_pct"] = dim_country["country_code"].map(_get_yr(2017))
    dim_country["val_2019_pct"] = dim_country["country_code"].map(_get_yr(2019))
    dim_country["val_2021_pct"] = dim_country["country_code"].map(_get_yr(2021))
    dim_country["total_gain_pp"] = (
        dim_country["latest_pct"] - dim_country["baseline_2000_pct"]
    ).round(4)
    dim_country["covid_velocity_pp_yr"] = (
        (dim_country["val_2021_pct"] - dim_country["val_2019_pct"]) / 2.0
    ).round(4)
    dim_country["pre_covid_velocity_pp_yr"] = (
        (dim_country["val_2019_pct"] - dim_country["val_2017_pct"]) / 2.0
    ).round(4)
    dim_country["archetype"] = None
    dim_country["forecast_2030_pct"] = None
    dim_country["forecast_model"] = None
    dim_country["forecast_r2"] = None

    # Create SQLite warehouse
    if DB_PATH.exists():
        DB_PATH.unlink()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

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
        dim_country[dim_cols].to_sql("dim_country", conn, if_exists="append", index=False)
        dim_year_df.to_sql("dim_year", conn, if_exists="append", index=False)
        df[
            [
                "country_code",
                "year",
                "internet_users_pct",
                "yoy_change_pp",
                "rolling_3yr_mean",
                "adoption_tier",
            ]
        ].to_sql("fact_internet_adoption", conn, if_exists="append", index=False)
        conn.commit()

    # Execute all 10 analytical SQL queries
    sql_results = execute_analytical_queries()
    (PROCESSED_DIR / "sql_results.json").write_text(
        json.dumps(sql_results, indent=2, allow_nan=False), encoding="utf-8"
    )

    n_economies = int(df["country_code"].nunique())
    expected_cells = n_economies * 25
    audit = {
        "rows_raw": int(len(df)),
        "unique_economies": n_economies,
        "year_min": int(df["year"].min()),
        "year_max": int(df["year"].max()),
        "expected_full_panel_cells": expected_cells,
        "observed_cells": int(len(df)),
        "overall_completeness_pct": round(len(df) / expected_cells * 100.0, 2),
        "balanced_panel_count": int(stats["balanced_panel"].sum()),
        "latest_2024_count": int((stats["latest_year"] == 2024).sum()),
        "stale_economies_count": int((stats["latest_year"] < 2024).sum()),
        "arab_world_count": int(df.loc[df["is_arab_world"] == 1, "country_code"].nunique()),
        "region_counts": (
            df[["country_code", "region"]].drop_duplicates()["region"].value_counts().to_dict()
        ),
    }
    print(
        f"[ETL] Rows={audit['rows_raw']} | Economies={audit['unique_economies']} | "
        f"Balanced={audit['balanced_panel_count']} | Completeness={audit['overall_completeness_pct']}% | "
        f"SQL Queries={len(sql_results)}"
    )
    return audit


def execute_analytical_queries() -> dict[str, list[dict]]:
    text = QUERIES_SQL.read_text(encoding="utf-8")
    pattern = re.compile(r"--\s*Q\d+:\s*(\w+)\s*\n(.*?)(?=\n--\s*Q\d+:|\Z)", re.DOTALL)
    results: dict[str, list[dict]] = {}
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        for name, query in pattern.findall(text):
            q = query.strip().rstrip(";")
            rows = [dict(r) for r in conn.execute(q).fetchall()]
            results[name] = rows
    return results


if __name__ == "__main__":
    run_etl()
