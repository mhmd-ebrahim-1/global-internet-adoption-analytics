"""Automated end-to-end verification tests for data, warehouse, ML, Power BI, Excel, charts, and HTML."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from pbi_cli.core.pbir_validators import validate_bindings_against_model, validate_report_full

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "warehouse.db"
FIG_DIR = ROOT / "outputs" / "figures"
EXCEL_PATH = ROOT / "outputs" / "excel" / "Global_Internet_Adoption_Analytics.xlsx"
DASH_PATH = ROOT / "outputs" / "dashboard" / "index.html"
PBI_ROOT = ROOT / "powerbi"
PBIP_PATH = PBI_ROOT / "GlobalInternetAdoption.pbip"
MODEL_DEF = PBI_ROOT / "GlobalInternetAdoption.SemanticModel" / "definition"
REPORT_DIR = PBI_ROOT / "GlobalInternetAdoption.Report"


def test_etl_invariants():
    raw = pd.read_csv(ROOT / "data" / "raw" / "wb-internet-filtered.csv")
    enr = pd.read_csv(PROCESSED / "internet_enriched.csv")
    cs = pd.read_csv(PROCESSED / "country_summary.csv")

    assert len(enr) == len(raw) == 4885
    assert enr["country_code"].nunique() == 210
    assert enr["region"].isna().sum() == 0
    assert "Unknown" not in enr["region"].unique()
    assert enr["internet_users_pct"].between(0, 100).all()
    assert cs["country_code"].nunique() == 210
    assert cs["archetype"].isna().sum() == 0


def test_sqlite_warehouse():
    assert DB_PATH.exists()
    with sqlite3.connect(DB_PATH) as conn:
        assert conn.execute("SELECT COUNT(*) FROM fact_internet_adoption").fetchone()[0] == 4885
        assert conn.execute("SELECT COUNT(*) FROM dim_country").fetchone()[0] == 210
        assert conn.execute("SELECT COUNT(*) FROM dim_year").fetchone()[0] == 31
        assert conn.execute("SELECT COUNT(*) FROM fact_forecasts_2030").fetchone()[0] == 210 * 6
        assert conn.execute("SELECT COUNT(*) FROM vw_latest_by_country").fetchone()[0] == 210
        assert conn.execute("SELECT COUNT(*) FROM vw_regional_annual").fetchone()[0] > 150


def test_forecasts_and_backtest():
    fc = pd.read_csv(PROCESSED / "forecasts_countries_2025_2030.csv")
    assert len(fc) == 210 * 6
    assert fc["forecast_pct"].between(0, 100).all()
    assert fc["lower_90_pct"].between(0, 100).all()
    assert fc["upper_90_pct"].between(0, 100).all()

    summary_text = (PROCESSED / "analytics_summary.json").read_text(encoding="utf-8")
    assert "NaN" not in summary_text and "Infinity" not in summary_text
    summary = json.loads(summary_text)
    bt = summary["backtest"]
    assert bt["logistic"]["pct_above_100"] == 0.0
    assert bt["logistic"]["rmse"] < bt["linear_ols_10yr"]["rmse"]


def test_static_charts():
    pngs = sorted(FIG_DIR.glob("*.png"))
    assert len(pngs) == 8
    for p in pngs:
        assert p.stat().st_size > 20_000, f"Chart too small: {p}"


def test_excel_workbook_structure_and_zero_errors():
    assert EXCEL_PATH.exists()
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=False)
    assert wb.sheetnames == [
        "Executive_Summary",
        "Regional_Trends",
        "Country_Summary",
        "MENA_Spotlight",
        "Clean_Data",
    ]
    lo_copy = EXCEL_PATH.parent / "_lo_check" / EXCEL_PATH.name
    if lo_copy.exists():
        wb_v = openpyxl.load_workbook(lo_copy, data_only=True)
        for sname in wb_v.sheetnames:
            for row in wb_v[sname].iter_rows(values_only=True):
                for val in row:
                    if isinstance(val, str):
                        for tok in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A"):
                            assert tok not in val, f"Formula error {tok} in {sname}: {val}"


def test_html_dashboard():
    assert DASH_PATH.exists() and DASH_PATH.stat().st_size > 100_000
    html = DASH_PATH.read_text(encoding="utf-8")
    assert "id=\"dashboard-data\"" in html
    assert "عربي" in html and "dir=\"rtl\"" in html
    assert "plotly" in html.lower() and "chart.js" in html.lower()


def test_powerbi_pbip_tmdl_and_pbir():
    assert PBIP_PATH.exists()
    pbip = json.loads(PBIP_PATH.read_text(encoding="utf-8"))
    # Schema rule: ONLY report artifact allowed in .pbip
    assert len(pbip["artifacts"]) == 1 and "report" in pbip["artifacts"][0]

    pbir = json.loads((REPORT_DIR / "definition.pbir").read_text(encoding="utf-8"))
    assert pbir["datasetReference"]["byPath"]["path"] == "../GlobalInternetAdoption.SemanticModel"

    # Full PBIR structural & schema validation
    full_val = validate_report_full(REPORT_DIR / "definition")
    assert full_val["valid"] is True, f"PBIR errors: {full_val['errors']}"

    # Validate TMDL via Microsoft's official TmdlSerializer
    import pbi_cli
    dll_dir = Path(pbi_cli.__file__).parent / "dlls"
    if str(dll_dir) not in os.environ.get("PATH", ""):
        os.environ["PATH"] = str(dll_dir) + os.pathsep + os.environ.get("PATH", "")
    import clr  # type: ignore
    clr.AddReference(str(dll_dir / "Microsoft.AnalysisServices.Tabular.dll"))
    from Microsoft.AnalysisServices.Tabular import TmdlSerializer  # type: ignore

    db = TmdlSerializer.DeserializeDatabaseFromFolder(str(MODEL_DEF))
    core_tables = {
        "Dim_Country",
        "Dim_Year",
        "Fact_Internet_Adoption",
        "Fact_Forecasts_2030",
        "Fact_Anomalies",
        "_Measures",
    }
    actual_tables = {str(t.Name) for t in db.Model.Tables}
    assert core_tables.issubset(actual_tables), f"Missing core tables: {core_tables - actual_tables}"
    assert db.Model.Relationships.Count >= 6
    assert sum(t.Measures.Count for t in db.Model.Tables) >= 25

    tables_list = [
        {
            "name": str(t.Name),
            "columns": [{"name": str(c.Name)} for c in t.Columns],
            "measures": [{"name": str(m.Name)} for m in t.Measures],
        }
        for t in db.Model.Tables
    ]
    bw = validate_bindings_against_model(REPORT_DIR / "definition", tables_list)
    assert len(bw) == 0, f"PBIR binding warnings: {bw}"

    # Schema regression checks: report.json CustomTheme & bookmarks explorationState.sections
    report_json = json.loads((REPORT_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
    custom_theme_name = report_json["themeCollection"]["customTheme"]["name"]
    reg_pkgs = [p for p in report_json["resourcePackages"] if p["name"] == "RegisteredResources"]
    assert len(reg_pkgs) == 1
    theme_item = reg_pkgs[0]["items"][0]
    assert theme_item["type"] == "CustomTheme"
    assert theme_item["name"] == custom_theme_name
    assert (REPORT_DIR / "StaticResources" / "RegisteredResources" / theme_item["path"]).exists()

    bm_files = list((REPORT_DIR / "definition" / "bookmarks").glob("*.bookmark.json"))
    assert len(bm_files) == 3
    for bf in bm_files:
        bdata = json.loads(bf.read_text(encoding="utf-8"))
        assert "sections" in bdata["explorationState"], f"Missing sections in {bf.name}"

    # Verify zero overlapping visuals and valid Desktop visualTypes/roles on all 5 pages
    pages_dir = REPORT_DIR / "definition" / "pages"
    page_dirs = [p for p in pages_dir.iterdir() if p.is_dir()]
    assert len(page_dirs) == 5
    forbidden_roles = {"Legend", "Details", "ColumnY", "LineY"}
    for pdir in page_dirs:
        boxes = []
        for vd in (pdir / "visuals").iterdir():
            vj = vd / "visual.json"
            if vj.exists():
                vdoc = json.loads(vj.read_text(encoding="utf-8"))
                vis = vdoc["visual"]
                assert vis["visualType"] != "stackedBarChart", f"Invalid visualType on {pdir.name}/{vd.name}"
                qs = vis.get("query", {}).get("queryState", {})
                assert not (set(qs.keys()) & forbidden_roles), f"Invalid role in {pdir.name}/{vd.name}: {list(qs.keys())}"
                pos = vdoc["position"]
                boxes.append((vd.name, pos["x"], pos["y"], pos["x"] + pos["width"], pos["y"] + pos["height"]))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                n1, x1a, y1a, x1b, y1b = boxes[i]
                n2, x2a, y2a, x2b, y2b = boxes[j]
                assert not (x1a < x2b - 1 and x1b > x2a + 1 and y1a < y2b - 1 and y1b > y2a + 1), (
                    f"Overlap on {pdir.name}: {n1} vs {n2}"
                )
