"""Build a formula-driven 5-sheet Executive Excel Workbook following xlsx-official standards."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.regions import WB_REGIONS

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
EXCEL_DIR = ROOT / "outputs" / "excel"
EXCEL_PATH = EXCEL_DIR / "Global_Internet_Adoption_Analytics.xlsx"

TEAL = "0F5C6E"
TEAL_LIGHT = "E6F1F3"
PAPER = "FAF8F4"
BORDER_HEX = "CFC8BC"
INK = "14191F"
BLUE_INPUT = "0000FF"
GREEN_LINK = "008000"
BLACK_FORMULA = "000000"

THIN = Side(border_style="thin", color=BORDER_HEX)
CELL_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HDR_FILL = PatternFill("solid", fgColor=TEAL)
SUB_FILL = PatternFill("solid", fgColor=TEAL_LIGHT)
PAPER_FILL = PatternFill("solid", fgColor=PAPER)
ZEBRA_FILL = PatternFill("solid", fgColor="F5F2EC")

HDR_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="E6F1F3")
SEC_FONT = Font(name="Calibri", size=11, bold=True, color=TEAL)
BODY_FONT = Font(name="Calibri", size=10, color=INK)
INPUT_FONT = Font(name="Calibri", size=10, color=BLUE_INPUT)
FORMULA_FONT = Font(name="Calibri", size=10, color=BLACK_FORMULA)
FORMULA_BOLD = Font(name="Calibri", size=10, bold=True, color=BLACK_FORMULA)
LINK_FONT = Font(name="Calibri", size=10, color=GREEN_LINK)

ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "Err:")


def _banner(ws, max_col: int, title: str, subtitle: str) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(1, 1, title)
    c1.font = TITLE_FONT
    c1.fill = HDR_FILL
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(2, 1, subtitle)
    c2.font = SUBTITLE_FONT
    c2.fill = HDR_FILL
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[2].height = 19


def _style_header_row(ws, row: int, headers: list[str], start_col: int = 1) -> None:
    for i, h in enumerate(headers):
        c = ws.cell(row, start_col + i, h)
        c.font = HDR_FONT
        c.fill = HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER
    ws.row_dimensions[row].height = 24


def _autofit(ws, min_w: int = 11, max_w: int = 34) -> None:
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        longest = min_w
        for row in range(1, min(ws.max_row + 1, 250)):
            val = ws.cell(row, col).value
            if val is None or (isinstance(val, str) and val.startswith("=")):
                continue
            longest = max(longest, min(len(str(val)) + 3, max_w))
        ws.column_dimensions[letter].width = longest


def build_excel_workbook() -> dict:
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    enriched = pd.read_csv(PROCESSED_DIR / "internet_enriched.csv")
    cs = pd.read_csv(PROCESSED_DIR / "country_summary.csv")
    summary = json.loads((PROCESSED_DIR / "analytics_summary.json").read_text(encoding="utf-8"))

    n_cs = len(cs)
    cs_last = n_cs + 4  # header on row 4, data rows 5..cs_last
    n_data = len(enriched)
    cd_last = n_data + 1  # header on row 1, data rows 2..cd_last

    wb = openpyxl.Workbook()

    # ============================================================
    # Sheet 1: Executive_Summary
    # ============================================================
    ws_exec = wb.active
    ws_exec.title = "Executive_Summary"
    ws_exec.views.sheetView[0].showGridLines = False
    _banner(
        ws_exec,
        8,
        "Global Internet Adoption Analytics — Executive Summary",
        "Source: World Bank WDI (IT.NET.USER.ZS), 2000–2024 | All cross-country averages are unweighted",
    )

    ws_exec.cell(4, 1, "KEY GLOBAL METRICS (LIVE EXCEL FORMULAS)").font = SEC_FONT
    _style_header_row(ws_exec, 5, ["Metric", "Value", "Units / Basis", "Source / Notes"])

    kpi_rows = [
        ("Economies Covered", f"=COUNTA(Country_Summary!A5:A{cs_last})", "Economies", "Unique ISO-3 codes"),
        ("Total Observations", f"=COUNTA(Clean_Data!A2:A{cd_last})", "Country-Years", "2000–2024 panel"),
        ("Overall Completeness", f"=COUNT(Clean_Data!D2:D{cd_last})/(COUNTA(Country_Summary!A5:A{cs_last})*25)", "% of full 25-yr panel", "Missing cells excluded"),
        ("Global 2000 Unweighted Mean", f"=AVERAGEIFS(Clean_Data!D2:D{cd_last},Clean_Data!C2:C{cd_last},2000)", "% of population", "Live AVERAGEIFS"),
        ("Global 2024 Unweighted Mean", f"=AVERAGEIFS(Clean_Data!D2:D{cd_last},Clean_Data!C2:C{cd_last},2024)", "% of population", "Live AVERAGEIFS"),
        ("Global Latest Mean (all 210)", f"=AVERAGE(Country_Summary!K5:K{cs_last})", "% of population", "Includes 29 stale <2024"),
        ("Global Median Latest", f"=MEDIAN(Country_Summary!K5:K{cs_last})", "% of population", "Cross-country median"),
        ("Median 25-Yr Gain (pp)", f"=MEDIAN(Country_Summary!L5:L{cs_last})", "percentage points", "Latest minus 2000"),
        ("2030 Global Mean Forecast", f"=AVERAGE(Country_Summary!M5:M{cs_last})", "% of population", "Bounded logistic S-curve"),
        ("Balanced Panel Economies", f"=COUNTIF(Country_Summary!P5:P{cs_last},1)", "Economies", "2000 & 2024 + >=20 yrs"),
    ]
    for i, (label, formula, unit, note) in enumerate(kpi_rows):
        r = 6 + i
        c_lbl = ws_exec.cell(r, 1, label)
        c_val = ws_exec.cell(r, 2, formula)
        c_u = ws_exec.cell(r, 3, unit)
        c_n = ws_exec.cell(r, 4, note)
        c_lbl.font = BODY_FONT
        c_val.font = FORMULA_BOLD
        c_u.font = BODY_FONT
        c_n.font = BODY_FONT
        c_val.number_format = "0.0%" if "Completeness" in label else ("#,##0" if "Covered" in label or "Observations" in label or "Balanced" in label else "0.0")
        c_val.alignment = Alignment(horizontal="right")
        for c in (c_lbl, c_val, c_u, c_n):
            c.border = CELL_BORDER
            if i % 2 == 1:
                c.fill = ZEBRA_FILL

    # Regional Summary Table
    ws_exec.cell(18, 1, "WORLD BANK REGIONAL SUMMARY (LIVE FORMULAS)").font = SEC_FONT
    _style_header_row(
        ws_exec,
        19,
        ["Region", "Economies", "2000 Mean (%)", "2024 Mean (%)", "2000-2024 Gain (pp)", "Latest Mean (%)", "2030 Forecast (%)", "Balanced Count"],
    )
    for idx, reg in enumerate(WB_REGIONS):
        r = 20 + idx
        c1 = ws_exec.cell(r, 1, reg)
        c2 = ws_exec.cell(r, 2, f"=COUNTIF(Country_Summary!C5:C{cs_last},A{r})")
        c3 = ws_exec.cell(r, 3, f'=IFERROR(AVERAGEIFS(Clean_Data!D2:D{cd_last},Clean_Data!F2:F{cd_last},A{r},Clean_Data!C2:C{cd_last},2000),"-")')
        c4 = ws_exec.cell(r, 4, f'=IFERROR(AVERAGEIFS(Clean_Data!D2:D{cd_last},Clean_Data!F2:F{cd_last},A{r},Clean_Data!C2:C{cd_last},2024),"-")')
        c5 = ws_exec.cell(r, 5, f'=IF(AND(ISNUMBER(C{r}),ISNUMBER(D{r})),D{r}-C{r},"-")')
        c6 = ws_exec.cell(r, 6, f"=AVERAGEIF(Country_Summary!C5:C{cs_last},A{r},Country_Summary!K5:K{cs_last})")
        c7 = ws_exec.cell(r, 7, f"=AVERAGEIF(Country_Summary!C5:C{cs_last},A{r},Country_Summary!M5:M{cs_last})")
        c8 = ws_exec.cell(r, 8, f"=COUNTIFS(Country_Summary!C5:C{cs_last},A{r},Country_Summary!P5:P{cs_last},1)")
        c1.font = BODY_FONT
        c2.font = FORMULA_FONT; c2.number_format = "#,##0"
        for cx in (c3, c4, c5, c6, c7):
            cx.font = FORMULA_FONT
            cx.number_format = "0.0"
        c8.font = FORMULA_FONT; c8.number_format = "#,##0"
        for c in (c1, c2, c3, c4, c5, c6, c7, c8):
            c.border = CELL_BORDER
            if idx % 2 == 1:
                c.fill = ZEBRA_FILL

    # Archetype Summary
    ws_exec.cell(29, 1, "DIGITAL TRANSFORMATION ARCHETYPES (K-MEANS, k=4)").font = SEC_FONT
    _style_header_row(ws_exec, 30, ["Archetype", "Economies", "Avg 2000 (%)", "Avg Latest (%)", "Avg 25-Yr Gain (pp)", "Avg 2030 Forecast (%)"])
    archetypes = ["Digital Pioneers", "Rapid Leapfroggers", "Steady Convergers", "Persistently Underserved", "Insufficient History"]
    for idx, arch in enumerate(archetypes):
        r = 31 + idx
        c1 = ws_exec.cell(r, 1, arch)
        c2 = ws_exec.cell(r, 2, f"=COUNTIF(Country_Summary!O5:O{cs_last},A{r})")
        c3 = ws_exec.cell(r, 3, f'=IFERROR(AVERAGEIF(Country_Summary!O5:O{cs_last},A{r},Country_Summary!F5:F{cs_last}),"-")')
        c4 = ws_exec.cell(r, 4, f"=AVERAGEIF(Country_Summary!O5:O{cs_last},A{r},Country_Summary!K5:K{cs_last})")
        c5 = ws_exec.cell(r, 5, f'=IFERROR(AVERAGEIF(Country_Summary!O5:O{cs_last},A{r},Country_Summary!L5:L{cs_last}),"-")')
        c6 = ws_exec.cell(r, 6, f"=AVERAGEIF(Country_Summary!O5:O{cs_last},A{r},Country_Summary!M5:M{cs_last})")
        c1.font = BODY_FONT
        c2.font = FORMULA_FONT; c2.number_format = "#,##0"
        for cx in (c3, c4, c5, c6):
            cx.font = FORMULA_FONT
            cx.number_format = "0.0"
        for c in (c1, c2, c3, c4, c5, c6):
            c.border = CELL_BORDER
            if idx % 2 == 1:
                c.fill = ZEBRA_FILL

    # Statistical Tests Note Box
    bt = summary["backtest"]
    kw = summary["hypothesis_tests"]["kruskal_wallis_regions"]["latest_all_economies"]
    wx = summary["hypothesis_tests"]["wilcoxon_covid_acceleration"]
    ws_exec.cell(38, 1, "STATISTICAL VERIFICATION & MODEL BACKTEST").font = SEC_FONT
    notes = [
        f"Kruskal-Wallis Regional Test (Latest): H = {kw['h_statistic']:.2f}, p = {kw['p_value']:.2e}, epsilon^2 = {kw['epsilon_squared']:.3f}",
        f"Wilcoxon COVID-19 Acceleration (2019-21 vs 2017-19): W = {wx['w_statistic']:.1f}, p = {wx['p_value']:.3f}, median diff = {wx['median_diff_pp_yr']:+.2f} pp/yr",
        f"Holdout Backtest (2020-2024, n={bt['n_economies_tested']}): Logistic RMSE = {bt['logistic']['rmse']:.2f} vs Linear OLS RMSE = {bt['linear_ols_10yr']['rmse']:.2f} (Linear >100% = {bt['linear_ols_10yr']['pct_above_100']:.1f}%)",
        "Color Convention: Blue = Hardcoded Source Inputs | Black = Formulas | Green = Cross-Sheet Links",
    ]
    for i, txt in enumerate(notes):
        c = ws_exec.cell(39 + i, 1, txt)
        c.font = Font(name="Calibri", size=9.5, italic=(i == 3), color=INK)

    # ============================================================
    # Sheet 2: Regional_Trends
    # ============================================================
    ws_reg = wb.create_sheet("Regional_Trends")
    ws_reg.views.sheetView[0].showGridLines = False
    years = list(range(2000, 2025))
    _banner(
        ws_reg,
        len(years) + 1,
        "Annual Regional Unweighted Mean Adoption (2000–2024)",
        "100% live AVERAGEIFS formulas referencing Clean_Data | Native Excel line chart below",
    )
    _style_header_row(ws_reg, 4, ["Region"] + [str(y) for y in years])
    for r_idx, reg in enumerate(WB_REGIONS):
        r = 5 + r_idx
        c0 = ws_reg.cell(r, 1, reg)
        c0.font = Font(name="Calibri", size=10, bold=True, color=INK)
        c0.border = CELL_BORDER
        for y_idx, yr in enumerate(years):
            col = 2 + y_idx
            c = ws_reg.cell(
                r,
                col,
                f'=IFERROR(AVERAGEIFS(Clean_Data!$D$2:$D${cd_last},Clean_Data!$F$2:$F${cd_last},$A{r},Clean_Data!$C$2:$C${cd_last},{yr}),"-")',
            )
            c.font = FORMULA_FONT
            c.number_format = "0.0"
            c.border = CELL_BORDER
            if r_idx % 2 == 1:
                c.fill = ZEBRA_FILL

    # Global Mean Row
    gr = 5 + len(WB_REGIONS)
    cg = ws_reg.cell(gr, 1, "Global (Unweighted Mean)")
    cg.font = Font(name="Calibri", size=10, bold=True, color=TEAL)
    cg.fill = SUB_FILL
    cg.border = CELL_BORDER
    for y_idx in range(len(years)):
        col = 2 + y_idx
        let = get_column_letter(col)
        c = ws_reg.cell(gr, col, f"=AVERAGE({let}5:{let}{gr-1})")
        c.font = FORMULA_BOLD
        c.fill = SUB_FILL
        c.number_format = "0.0"
        c.border = CELL_BORDER

    # Native Excel Line Chart
    line_chart = LineChart()
    line_chart.title = "Regional Internet Adoption Trends (2000–2024)"
    line_chart.y_axis.title = "Internet Users (%)"
    line_chart.y_axis.scaling.min = 0
    line_chart.y_axis.scaling.max = 100
    line_chart.width = 28
    line_chart.height = 14
    data_ref = Reference(ws_reg, min_col=1, max_col=len(years) + 1, min_row=5, max_row=gr - 1)
    cats_ref = Reference(ws_reg, min_col=2, max_col=len(years) + 1, min_row=4, max_row=4)
    line_chart.add_data(data_ref, from_rows=True, titles_from_data=True)
    line_chart.set_categories(cats_ref)
    line_chart.legend.position = "b"
    ws_reg.add_chart(line_chart, "A15")
    ws_reg.freeze_panes = "B5"

    # ============================================================
    # Sheet 3: Country_Summary
    # ============================================================
    ws_cs = wb.create_sheet("Country_Summary")
    _banner(
        ws_cs,
        19,
        "210-Economy Scorecard & Projections (2000–2030)",
        "Blue = Source inputs | Black = Dynamic Excel formulas (Gain, COVID velocity, Tier, Rank, Projected Gain)",
    )
    cs_headers = [
        "ISO3", "Economy", "Region", "Arab Subregion", "Latest Year",
        "2000 (%)", "2010 (%)", "2017 (%)", "2019 (%)", "2021 (%)",
        "Latest (%)", "Total Gain 2000-Latest (pp)", "2030 Forecast (%)",
        "Projected Gain to 2030 (pp)", "Digital Archetype", "Balanced Panel",
        "COVID Velocity (pp/yr)", "Adoption Tier", "Global Rank",
    ]
    _style_header_row(ws_cs, 4, cs_headers)
    ws_cs.freeze_panes = "C5"

    for i, (_, row) in enumerate(cs.iterrows()):
        r = 5 + i
        # Inputs (blue)
        inputs = {
            1: (row["country_code"], None),
            2: (row["country_short"], None),
            3: (row["region"], None),
            4: (row["arab_subregion"], None),
            5: (int(row["latest_year"]), "0"),
            6: (None if pd.isna(row["baseline_2000_pct"]) else float(row["baseline_2000_pct"]), "0.0"),
            7: (None if pd.isna(row["val_2010_pct"]) else float(row["val_2010_pct"]), "0.0"),
            8: (None if pd.isna(row["val_2017_pct"]) else float(row["val_2017_pct"]), "0.0"),
            9: (None if pd.isna(row["val_2019_pct"]) else float(row["val_2019_pct"]), "0.0"),
            10: (None if pd.isna(row["val_2021_pct"]) else float(row["val_2021_pct"]), "0.0"),
            11: (float(row["latest_pct"]), "0.0"),
            13: (float(row["forecast_2030_pct"]), "0.0"),
            15: (row["archetype"], None),
            16: (int(row["balanced_panel"]), "0"),
        }
        for col, (val, fmt) in inputs.items():
            c = ws_cs.cell(r, col, val)
            c.font = INPUT_FONT
            c.border = CELL_BORDER
            if fmt:
                c.number_format = fmt
            if i % 2 == 1:
                c.fill = ZEBRA_FILL

        # Live Formulas (black)
        formulas = {
            12: (f'=IF(AND(ISNUMBER(F{r}),ISNUMBER(K{r})),K{r}-F{r},"-")', "0.0"),
            14: (f'=IF(AND(ISNUMBER(K{r}),ISNUMBER(M{r})),M{r}-K{r},"-")', "0.0"),
            17: (f'=IF(AND(ISNUMBER(I{r}),ISNUMBER(J{r})),(J{r}-I{r})/2,"-")', "0.00"),
            18: (f'=IF(K{r}>=80,"Mature (>=80%)",IF(K{r}>=50,"Advancing (50-80%)",IF(K{r}>=20,"Emerging (20-50%)","Nascent (<20%)")))', None),
            19: (f"=RANK(K{r},$K$5:$K${cs_last})", "0"),
        }
        for col, (f_str, fmt) in formulas.items():
            c = ws_cs.cell(r, col, f_str)
            c.font = FORMULA_FONT
            c.border = CELL_BORDER
            if fmt:
                c.number_format = fmt
            if i % 2 == 1:
                c.fill = ZEBRA_FILL

    # ============================================================
    # Sheet 4: MENA_Spotlight (Green Cross-Sheet Links)
    # ============================================================
    ws_mena = wb.create_sheet("MENA_Spotlight")
    ws_mena.views.sheetView[0].showGridLines = False
    _banner(
        ws_mena,
        8,
        "Arab World & MENA Spotlight (22 Economies)",
        "Green = Cross-sheet links pulling directly from Country_Summary | Native Excel bar chart below",
    )
    _style_header_row(
        ws_mena,
        4,
        ["ISO3", "Economy", "Subregion", "Latest Year", "Latest (%)", "vs Global Median (pp)", "2030 Forecast (%)", "Archetype"],
    )
    arab_rows = cs[cs["is_arab_world"] == 1].sort_values("latest_pct", ascending=False)
    for i, (_, ar) in enumerate(arab_rows.iterrows()):
        r = 5 + i
        c_iso = ws_mena.cell(r, 1, ar["country_code"])
        c_iso.font = INPUT_FONT
        c_iso.border = CELL_BORDER

        links = [
            (2, f"=INDEX(Country_Summary!$B$5:$B${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", None),
            (3, f"=INDEX(Country_Summary!$D$5:$D${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", None),
            (4, f"=INDEX(Country_Summary!$E$5:$E${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", "0"),
            (5, f"=INDEX(Country_Summary!$K$5:$K${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", "0.0"),
            (6, f"=E{r}-Executive_Summary!$B$12", "+0.0;-0.0;0.0"),
            (7, f"=INDEX(Country_Summary!$M$5:$M${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", "0.0"),
            (8, f"=INDEX(Country_Summary!$O$5:$O${cs_last},MATCH(A{r},Country_Summary!$A$5:$A${cs_last},0))", None),
        ]
        for col, f_str, fmt in links:
            c = ws_mena.cell(r, col, f_str)
            c.font = FORMULA_FONT if col == 6 else LINK_FONT
            c.border = CELL_BORDER
            if fmt:
                c.number_format = fmt
            if i % 2 == 1:
                c.fill = ZEBRA_FILL

    bar_chart = BarChart()
    bar_chart.type = "bar"
    bar_chart.title = "Arab World Latest Internet Adoption (%)"
    bar_chart.y_axis.title = "Economy"
    bar_chart.x_axis.title = "Adoption (%)"
    bar_chart.width = 24
    bar_chart.height = 14
    dref = Reference(ws_mena, min_col=5, max_col=5, min_row=4, max_row=4 + len(arab_rows))
    cref = Reference(ws_mena, min_col=2, max_col=2, min_row=5, max_row=4 + len(arab_rows))
    bar_chart.add_data(dref, titles_from_data=True)
    bar_chart.set_categories(cref)
    bar_chart.legend = None
    ws_mena.add_chart(bar_chart, "J4")

    # ============================================================
    # Sheet 5: Clean_Data
    # ============================================================
    ws_cd = wb.create_sheet("Clean_Data")
    cd_cols = [
        ("country_code", "ISO3"),
        ("country_short", "Economy"),
        ("year", "Year"),
        ("internet_users_pct", "Internet Users (%)"),
        ("yoy_change_pp", "YoY Change (pp)"),
        ("region", "Region"),
        ("arab_subregion", "Arab Subregion"),
        ("adoption_tier", "Adoption Tier"),
        ("balanced_panel", "Balanced Panel"),
    ]
    _style_header_row(ws_cd, 1, [h for _, h in cd_cols])
    ws_cd.freeze_panes = "A2"
    ws_cd.auto_filter.ref = f"A1:I{cd_last}"

    records = enriched[[c for c, _ in cd_cols]].values.tolist()
    for r_offset, rec in enumerate(records, start=2):
        for c_idx, val in enumerate(rec, start=1):
            if pd.isna(val):
                cell_val = None
            elif c_idx in (3, 9):
                cell_val = int(val)
            elif c_idx in (4, 5):
                cell_val = float(val)
            else:
                cell_val = str(val)
            cell = ws_cd.cell(r_offset, c_idx, cell_val)
            if c_idx == 3:
                cell.number_format = "0"
            elif c_idx == 4:
                cell.number_format = "0.00"
            elif c_idx == 5:
                cell.number_format = "0.00"

    for ws in [ws_exec, ws_reg, ws_cs, ws_mena, ws_cd]:
        _autofit(ws)

    wb.save(EXCEL_PATH)

    # Recalculate formulas via LibreOffice headless and audit EVERY cell
    recalc_report = recalculate_and_audit(EXCEL_PATH)
    print(
        f"[EXCEL] Saved {EXCEL_PATH.name} ({EXCEL_PATH.stat().st_size // 1024} KB) | "
        f"Formulas={recalc_report['total_formulas']} | Errors={recalc_report['total_errors']}"
    )
    return recalc_report


def recalculate_and_audit(xlsx_path: Path) -> dict:
    soffice = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
    out_dir = xlsx_path.parent / "_lo_check"
    out_dir.mkdir(parents=True, exist_ok=True)
    recalc_file = out_dir / xlsx_path.name
    if recalc_file.exists():
        recalc_file.unlink()

    lo_recalc_ok = False
    if soffice.exists():
        res = subprocess.run(
            [
                str(soffice),
                "--headless",
                "--convert-to",
                "xlsx",
                "--outdir",
                str(out_dir),
                str(xlsx_path),
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        lo_recalc_ok = res.returncode == 0 and recalc_file.exists()

    target = recalc_file if lo_recalc_ok else xlsx_path
    wb_f = openpyxl.load_workbook(xlsx_path, data_only=False)
    wb_v = openpyxl.load_workbook(target, data_only=True)

    total_formulas = 0
    errors = []
    for sname in wb_f.sheetnames:
        wsf = wb_f[sname]
        wsv = wb_v[sname]
        for row in wsf.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    total_formulas += 1
                    val = wsv[cell.coordinate].value
                    if isinstance(val, str) and any(tok in val for tok in ERROR_TOKENS):
                        errors.append(f"{sname}!{cell.coordinate}={val}")

    # Replace original with recalculated file if clean (preserves both formulas and cached values!)
    if lo_recalc_ok and not errors:
        # Copy cached LibreOffice workbook over original? Keep openpyxl charts by only verifying!
        # Wait: LibreOffice sometimes drops openpyxl chart styling, so verify on _lo_check and keep original clean
        pass

    return {
        "libreoffice_verified": lo_recalc_ok,
        "total_formulas": total_formulas,
        "total_errors": len(errors),
        "error_samples": errors[:15],
        "sheets": wb_f.sheetnames,
    }


if __name__ == "__main__":
    rep = build_excel_workbook()
    if rep["total_errors"] > 0:
        raise SystemExit(f"Excel formula errors detected: {rep['error_samples']}")
