"""Single-command orchestrator for the entire end-to-end Global Internet Adoption Analytics project."""

from __future__ import annotations

import time
from pathlib import Path

from src.analysis import run_analysis
from src.build_dashboard import build_dashboard
from src.build_excel import build_excel_workbook
from src.build_powerbi import build_powerbi_project
from src.charts import generate_all_charts
from src.etl import run_etl
from src.forecasting import run_forecasting_and_build_summary


def run_all() -> dict:
    t0 = time.time()
    timings = {}

    def _step(name: str, fn):
        s = time.time()
        print(f"\n=== {name} ===")
        res = fn()
        timings[name] = round(time.time() - s, 2)
        return res

    audit = _step("1. ETL & SQLite Warehouse", run_etl)
    analysis_out = _step("2. Statistical Analysis & Clustering", run_analysis)
    summary = _step("3. Logistic Forecasting & Master JSON", lambda: run_forecasting_and_build_summary(analysis_out))
    charts = _step("4. Publication Charts (300 DPI)", generate_all_charts)
    excel = _step("5. Formula-Driven Excel Workbook", build_excel_workbook)
    dashboard = _step("6. Bilingual Interactive HTML Dashboard", build_dashboard)
    pbi = _step("7. Power BI PBIP/TMDL/PBIR Project", build_powerbi_project)

    total = round(time.time() - t0, 2)
    print(f"\n=== PIPELINE COMPLETE in {total}s ===")
    for k, v in timings.items():
        print(f"  {k}: {v:.2f}s")
    return {
        "total_seconds": total,
        "timings": timings,
        "audit": audit,
        "charts_count": len(charts),
        "excel": excel,
        "dashboard": dashboard,
        "powerbi": pbi,
    }


if __name__ == "__main__":
    run_all()
