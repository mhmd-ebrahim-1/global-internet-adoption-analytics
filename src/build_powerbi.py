"""Build a production Power BI PBIP project (TMDL Semantic Model + 5-Page PBIR Report) via pbi-cli."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from pbi_cli.core.pbir_validators import validate_bindings_against_model, validate_report_full
from pbi_cli.core.visual_backend import visual_bind

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
PBI_ROOT = ROOT / "powerbi"
PROJECT_NAME = "GlobalInternetAdoption"
MODEL_DIR = PBI_ROOT / f"{PROJECT_NAME}.SemanticModel"
REPORT_DIR = PBI_ROOT / f"{PROJECT_NAME}.Report"
THEME_PATH = PBI_ROOT / "theme" / "editorial_worldbank_theme.json"
PBIP_FILE = PBI_ROOT / f"{PROJECT_NAME}.pbip"


def _run_pbi(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = ["pbi", *args]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
    if check and res.returncode != 0:
        raise RuntimeError(
            f"pbi command failed: {' '.join(cmd)}\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"
        )
    return res


def _m_path(filename: str) -> str:
    return str(PROCESSED_DIR / filename)


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def _write_theme() -> None:
    # Strictly safe top-level keys per Power BI theme schema (no invalid border.radius or dropShadow.position)
    theme = {
        "name": "Editorial World Bank",
        "dataColors": [
            "#0F5C6E",
            "#C84B31",
            "#2E7D6B",
            "#D98A2B",
            "#2B6CB0",
            "#7C5295",
            "#8B5E3C",
            "#5A6572",
            "#3B8EA5",
            "#E07A5F",
            "#4A9D8F",
            "#B5651D",
        ],
        "background": "#FAF8F4",
        "foreground": "#14191F",
        "tableAccent": "#0F5C6E",
        "textClasses": {
            "callout": {
                "fontSize": 26,
                "fontFace": "Segoe UI Semibold",
                "color": "#0F5C6E",
            },
            "title": {
                "fontSize": 12,
                "fontFace": "Segoe UI Semibold",
                "color": "#14191F",
            },
            "header": {
                "fontSize": 10,
                "fontFace": "Segoe UI Semibold",
                "color": "#14191F",
            },
            "label": {
                "fontSize": 9,
                "fontFace": "Segoe UI",
                "color": "#5A6572",
            },
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#FFFFFF"}},
                            "transparency": 0,
                        }
                    ],
                    "border": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#E2DDD3"}},
                        }
                    ],
                    "title": [
                        {
                            "show": True,
                            "fontColor": {"solid": {"color": "#14191F"}},
                            "fontSize": 11,
                            "fontFamily": "Segoe UI Semibold",
                        }
                    ],
                }
            },
            "pageNavigator": {
                "*": {
                    "background": [
                        {
                            "show": False,
                        }
                    ],
                    "border": [
                        {
                            "show": False,
                        }
                    ],
                }
            },
            "azureMap": {
                "*": {
                    "bubbleLayer": [
                        {
                            "bubbleRadius": 4,
                            "minBubbleRadius": 3,
                            "maxRadius": 12,
                        }
                    ],
                }
            },
            "card": {
                "*": {
                    "categoryLabels": [
                        {
                            "show": False,
                            "color": {"solid": {"color": "#5A6572"}},
                            "fontSize": 9,
                        }
                    ],
                    "labels": [
                        {
                            "color": {"solid": {"color": "#0F5C6E"}},
                            "fontSize": 22,
                        }
                    ],
                }
            },
            "slicer": {
                "*": {
                    "background": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#F3EFE8"}},
                        }
                    ],
                    "border": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#DED8CE"}},
                        }
                    ],
                }
            },
        },
    }
    THEME_PATH.parent.mkdir(parents=True, exist_ok=True)
    THEME_PATH.write_text(json.dumps(theme, indent=2) + "\n", encoding="utf-8")


def _write_tmdl_semantic_model() -> None:
    defn = MODEL_DIR / "definition"
    tables_dir = defn / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    _write_text(
        defn / "database.tmdl",
        """database
\tcompatibilityLevel: 1567""",
    )

    _write_text(
        defn / "model.tmdl",
        """model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-US
\tdiscourageImplicitMeasures

ref table Dim_Country
ref table Dim_Year
ref table Fact_Internet_Adoption
ref table Fact_Forecasts_2030
ref table Fact_Anomalies
ref table _Measures""",
    )

    _write_text(
        defn / "relationships.tmdl",
        """relationship r_adoption_country
\tfromColumn: Fact_Internet_Adoption.country_code
\ttoColumn: Dim_Country.country_code

relationship r_adoption_year
\tfromColumn: Fact_Internet_Adoption.year
\ttoColumn: Dim_Year.year

relationship r_forecast_country
\tfromColumn: Fact_Forecasts_2030.country_code
\ttoColumn: Dim_Country.country_code

relationship r_forecast_year
\tfromColumn: Fact_Forecasts_2030.year
\ttoColumn: Dim_Year.year

relationship r_anomaly_country
\tfromColumn: Fact_Anomalies.country_code
\ttoColumn: Dim_Country.country_code

relationship r_anomaly_year
\tfromColumn: Fact_Anomalies.year
\ttoColumn: Dim_Year.year""",
    )

    # 1. Dim_Country
    dim_country_csv = _m_path("country_summary.csv")
    _write_text(
        tables_dir / "Dim_Country.tmdl",
        f"""table Dim_Country

\tcolumn country_code
\t\tdataType: string
\t\tisKey
\t\tsummarizeBy: none
\t\tsourceColumn: country_code

\tcolumn country
\t\tdataType: string
\t\tdataCategory: Country
\t\tsummarizeBy: none
\t\tsourceColumn: country

\tcolumn country_short
\t\tdataType: string
\t\tdataCategory: Country
\t\tsummarizeBy: none
\t\tsourceColumn: country_short

\tcolumn region
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: region

\tcolumn is_arab_world
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: is_arab_world

\tcolumn arab_world_label
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: arab_world_label

\tcolumn arab_subregion
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: arab_subregion

\tcolumn balanced_panel
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: balanced_panel

\tcolumn balanced_panel_label
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: balanced_panel_label

\tcolumn is_stale
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: is_stale

\tcolumn first_year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: first_year

\tcolumn latest_year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: latest_year

\tcolumn years_reported
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: years_reported

\tcolumn missing_years_count
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: missing_years_count

\tcolumn completeness_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: completeness_pct

\tcolumn baseline_2000_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: baseline_2000_pct

\tcolumn val_2010_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: val_2010_pct

\tcolumn val_2017_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: val_2017_pct

\tcolumn val_2019_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: val_2019_pct

\tcolumn val_2021_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: val_2021_pct

\tcolumn latest_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: latest_pct

\tcolumn total_gain_pp
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: total_gain_pp

\tcolumn covid_velocity_pp_yr
\t\tdataType: double
\t\tformatString: 0.00
\t\tsummarizeBy: none
\t\tsourceColumn: covid_velocity_pp_yr

\tcolumn pre_covid_velocity_pp_yr
\t\tdataType: double
\t\tformatString: 0.00
\t\tsummarizeBy: none
\t\tsourceColumn: pre_covid_velocity_pp_yr

\tcolumn adoption_tier_latest
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: adoption_tier_latest

\tcolumn archetype
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: archetype

\tcolumn forecast_2030_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: forecast_2030_pct

\tcolumn forecast_model
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: forecast_model

\tcolumn forecast_r2
\t\tdataType: double
\t\tformatString: 0.000
\t\tsummarizeBy: none
\t\tsourceColumn: forecast_r2

\tpartition Dim_Country = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("{dim_country_csv}"), [Delimiter=",", Columns=29, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {{{{"country_code", type text}}, {{"country", type text}}, {{"country_short", type text}}, {{"region", type text}}, {{"is_arab_world", Int64.Type}}, {{"arab_world_label", type text}}, {{"arab_subregion", type text}}, {{"balanced_panel", Int64.Type}}, {{"balanced_panel_label", type text}}, {{"is_stale", Int64.Type}}, {{"first_year", Int64.Type}}, {{"latest_year", Int64.Type}}, {{"years_reported", Int64.Type}}, {{"missing_years_count", Int64.Type}}, {{"completeness_pct", type number}}, {{"baseline_2000_pct", type number}}, {{"val_2010_pct", type number}}, {{"val_2017_pct", type number}}, {{"val_2019_pct", type number}}, {{"val_2021_pct", type number}}, {{"latest_pct", type number}}, {{"total_gain_pp", type number}}, {{"covid_velocity_pp_yr", type number}}, {{"pre_covid_velocity_pp_yr", type number}}, {{"adoption_tier_latest", type text}}, {{"archetype", type text}}, {{"forecast_2030_pct", type number}}, {{"forecast_model", type text}}, {{"forecast_r2", type number}}}}, "en-US")
\t\t\tin
\t\t\t    ChangedType""",
    )

    # 2. Dim_Year
    dim_year_csv = _m_path("dim_year.csv")
    _write_text(
        tables_dir / "Dim_Year.tmdl",
        f"""table Dim_Year

\tcolumn year
\t\tdataType: int64
\t\tisKey
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn date_key
\t\tdataType: dateTime
\t\tformatString: yyyy-mm-dd
\t\tsummarizeBy: none
\t\tsourceColumn: date_key

\tcolumn decade
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: decade

\tcolumn era
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: era

\tcolumn is_forecast_year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: is_forecast_year

\tcolumn period_type
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: period_type

\tpartition Dim_Year = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("{dim_year_csv}"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {{{{"year", Int64.Type}}, {{"date_key", type date}}, {{"decade", type text}}, {{"era", type text}}, {{"is_forecast_year", Int64.Type}}, {{"period_type", type text}}}}, "en-US")
\t\t\tin
\t\t\t    ChangedType""",
    )

    # 3. Fact_Internet_Adoption
    fact_csv = _m_path("internet_enriched.csv")
    _write_text(
        tables_dir / "Fact_Internet_Adoption.tmdl",
        f"""table Fact_Internet_Adoption

\tcolumn country_code
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: country_code

\tcolumn year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn internet_users_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: internet_users_pct

\tcolumn yoy_change_pp
\t\tdataType: double
\t\tformatString: 0.00
\t\tsummarizeBy: none
\t\tsourceColumn: yoy_change_pp

\tcolumn rolling_3yr_mean
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: rolling_3yr_mean

\tcolumn adoption_tier
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: adoption_tier

\tpartition Fact_Internet_Adoption = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("{fact_csv}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    SelectedCols = Table.SelectColumns(PromotedHeaders, {{"country_code", "year", "internet_users_pct", "yoy_change_pp", "rolling_3yr_mean", "adoption_tier"}}),
\t\t\t    ChangedType = Table.TransformColumnTypes(SelectedCols, {{{{"country_code", type text}}, {{"year", Int64.Type}}, {{"internet_users_pct", type number}}, {{"yoy_change_pp", type number}}, {{"rolling_3yr_mean", type number}}, {{"adoption_tier", type text}}}}, "en-US")
\t\t\tin
\t\t\t    ChangedType""",
    )

    # 4. Fact_Forecasts_2030
    fc_csv = _m_path("forecasts_countries_2025_2030.csv")
    _write_text(
        tables_dir / "Fact_Forecasts_2030.tmdl",
        f"""table Fact_Forecasts_2030

\tcolumn country_code
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: country_code

\tcolumn year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn forecast_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: forecast_pct

\tcolumn lower_90_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: lower_90_pct

\tcolumn upper_90_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: upper_90_pct

\tcolumn model_used
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: model_used

\tpartition Fact_Forecasts_2030 = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("{fc_csv}"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {{{{"country_code", type text}}, {{"year", Int64.Type}}, {{"forecast_pct", type number}}, {{"lower_90_pct", type number}}, {{"upper_90_pct", type number}}, {{"model_used", type text}}}}, "en-US")
\t\t\tin
\t\t\t    ChangedType""",
    )

    # 5. Fact_Anomalies
    anom_csv = _m_path("anomalies_drops.csv")
    _write_text(
        tables_dir / "Fact_Anomalies.tmdl",
        f"""table Fact_Anomalies

\tcolumn country_code
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: country_code

\tcolumn year
\t\tdataType: int64
\t\tformatString: 0
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn prev_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: prev_pct

\tcolumn curr_pct
\t\tdataType: double
\t\tformatString: 0.0
\t\tsummarizeBy: none
\t\tsourceColumn: curr_pct

\tcolumn yoy_change_pp
\t\tdataType: double
\t\tformatString: 0.00
\t\tsummarizeBy: none
\t\tsourceColumn: yoy_change_pp

\tcolumn anomaly_type
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: anomaly_type

\tcolumn severity
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: severity

\tpartition Fact_Anomalies = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("{anom_csv}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    SelectedCols = Table.SelectColumns(PromotedHeaders, {{"country_code", "year", "prev_pct", "curr_pct", "yoy_change_pp", "anomaly_type", "severity"}}),
\t\t\t    ChangedType = Table.TransformColumnTypes(SelectedCols, {{{{"country_code", type text}}, {{"year", Int64.Type}}, {{"prev_pct", type number}}, {{"curr_pct", type number}}, {{"yoy_change_pp", type number}}, {{"anomaly_type", type text}}, {{"severity", type text}}}}, "en-US")
\t\t\tin
\t\t\t    ChangedType""",
    )

    # 6. _Measures (dedicated measure table with 26 organized DAX measures)
    _write_text(
        tables_dir / "_Measures.tmdl",
        """table _Measures

\tcolumn Placeholder
\t\tdataType: int64
\t\tisHidden
\t\tsummarizeBy: none
\t\tsourceColumn: [Placeholder]

\tmeasure 'Economies Count' = DISTINCTCOUNT(Dim_Country[country_code])
\t\tformatString: #,##0
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Observations Count' = COUNTROWS(Fact_Internet_Adoption)
\t\tformatString: #,##0
\t\tdisplayFolder: 05 Data Quality

\tmeasure 'Reporting Countries' = DISTINCTCOUNT(Fact_Internet_Adoption[country_code])
\t\tformatString: #,##0
\t\tdisplayFolder: 05 Data Quality

\tmeasure 'Avg Adoption (%)' = AVERAGE(Fact_Internet_Adoption[internet_users_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Median Adoption (%)' = MEDIAN(Fact_Internet_Adoption[internet_users_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Min Adoption (%)' = MIN(Fact_Internet_Adoption[internet_users_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Max Adoption (%)' = MAX(Fact_Internet_Adoption[internet_users_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Balanced Panel Avg (%)' = CALCULATE(AVERAGE(Fact_Internet_Adoption[internet_users_pct]), Dim_Country[balanced_panel] = 1)
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Latest Avg Adoption (%)' = AVERAGE(Dim_Country[latest_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Latest Median Adoption (%)' = MEDIAN(Dim_Country[latest_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 01 Core KPIs

\tmeasure 'Baseline 2000 Avg (%)' = AVERAGE(Dim_Country[baseline_2000_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Avg 25-Yr Gain (pp)' = AVERAGE(Dim_Country[total_gain_pp])
\t\tformatString: +0.0;-0.0;0.0
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Median 25-Yr Gain (pp)' = MEDIAN(Dim_Country[total_gain_pp])
\t\tformatString: +0.0;-0.0;0.0
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'YoY Change (pp)' = AVERAGE(Fact_Internet_Adoption[yoy_change_pp])
\t\tformatString: +0.00;-0.00;0.00
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'P10 Adoption (%)' = PERCENTILEX.INC(VALUES(Fact_Internet_Adoption[country_code]), CALCULATE(AVERAGE(Fact_Internet_Adoption[internet_users_pct])), 0.10)
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'P90 Adoption (%)' = PERCENTILEX.INC(VALUES(Fact_Internet_Adoption[country_code]), CALCULATE(AVERAGE(Fact_Internet_Adoption[internet_users_pct])), 0.90)
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Digital Divide P90-P10 (pp)' = [P90 Adoption (%)] - [P10 Adoption (%)]
\t\tformatString: 0.0
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Avg COVID Velocity (pp/yr)' = AVERAGE(Dim_Country[covid_velocity_pp_yr])
\t\tformatString: +0.00;-0.00;0.00
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Avg Pre-COVID Velocity (pp/yr)' = AVERAGE(Dim_Country[pre_covid_velocity_pp_yr])
\t\tformatString: +0.00;-0.00;0.00
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'COVID Acceleration (pp/yr)' = [Avg COVID Velocity (pp/yr)] - [Avg Pre-COVID Velocity (pp/yr)]
\t\tformatString: +0.00;-0.00;0.00
\t\tdisplayFolder: 02 Growth & Convergence

\tmeasure 'Forecast Avg (%)' = AVERAGE(Fact_Forecasts_2030[forecast_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 03 Forecasting 2025-2030

\tmeasure 'Forecast 2030 Avg (%)' = AVERAGE(Dim_Country[forecast_2030_pct])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 03 Forecasting 2025-2030

\tmeasure 'Actual + Forecast (%)' = COALESCE([Avg Adoption (%)], [Forecast Avg (%)])
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 03 Forecasting 2025-2030

\tmeasure 'Projected Gain to 2030 (pp)' = [Forecast 2030 Avg (%)] - [Latest Avg Adoption (%)]
\t\tformatString: +0.0;-0.0;0.0
\t\tdisplayFolder: 03 Forecasting 2025-2030

\tmeasure 'Arab World Avg (%)' = CALCULATE([Latest Avg Adoption (%)], Dim_Country[is_arab_world] = 1)
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 04 MENA & Arab World

\tmeasure 'Data Completeness (%)' = DIVIDE(COUNTROWS(Fact_Internet_Adoption), DISTINCTCOUNT(Dim_Country[country_code]) * 25, 0) * 100
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 05 Data Quality

\tmeasure 'Stale Economies (<2024)' = CALCULATE(DISTINCTCOUNT(Dim_Country[country_code]), Dim_Country[is_stale] = 1)
\t\tformatString: #,##0
\t\tdisplayFolder: 05 Data Quality

\tmeasure 'Anomaly Events' = COUNTROWS(Fact_Anomalies)
\t\tformatString: #,##0
\t\tdisplayFolder: 05 Data Quality

\tmeasure 'Tier Status Color' = SWITCH(TRUE(), [Latest Avg Adoption (%)] >= 80, "#0F5C6E", [Latest Avg Adoption (%)] >= 50, "#2E7D6B", [Latest Avg Adoption (%)] >= 20, "#D98A2B", "#C84B31")
\t\tdisplayFolder: 06 Formatting

\tpartition _Measures = calculated
\t\tmode: import
\t\tsource = DATATABLE("Placeholder", INTEGER, {{1}})""",
    )


def _validate_tmdl_with_microsoft_serializer() -> dict[str, Any]:
    """Validate generated TMDL using Microsoft's official Analysis Services Tabular TmdlSerializer."""
    import pbi_cli

    dll_dir = Path(pbi_cli.__file__).parent / "dlls"
    if str(dll_dir) not in os.environ.get("PATH", ""):
        os.environ["PATH"] = str(dll_dir) + os.pathsep + os.environ.get("PATH", "")

    import clr  # type: ignore

    clr.AddReference(str(dll_dir / "Microsoft.AnalysisServices.Tabular.dll"))
    from Microsoft.AnalysisServices.Tabular import TmdlSerializer  # type: ignore

    defn_dir = str(MODEL_DIR / "definition")
    db = TmdlSerializer.DeserializeDatabaseFromFolder(defn_dir)
    model = db.Model
    n_tables = model.Tables.Count
    n_rels = model.Relationships.Count
    n_measures = sum(t.Measures.Count for t in model.Tables)
    return {
        "valid": True,
        "tables": int(n_tables),
        "relationships": int(n_rels),
        "measures": int(n_measures),
        "model_tables_list": [
            {
                "name": str(t.Name),
                "columns": [{"name": str(c.Name)} for c in t.Columns],
                "measures": [{"name": str(m.Name)} for m in t.Measures],
            }
            for t in model.Tables
        ],
    }


def _add_and_bind(
    page: str,
    vtype: str,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str | None = None,
    bindings: list[dict[str, Any]] | None = None,
    border_show: bool = True,
    background_show: bool = True,
) -> None:
    _run_pbi(
        [
            "visual",
            "--no-sync",
            "-p",
            str(REPORT_DIR),
            "add",
            "--page",
            page,
            "--type",
            vtype,
            "--name",
            name,
            "--x",
            str(x),
            "--y",
            str(y),
            "--width",
            str(w),
            "--height",
            str(h),
        ]
    )
    if bindings:
        res = visual_bind(
            REPORT_DIR / "definition",
            page,
            name,
            bindings=bindings,
        )
        if res.get("warnings"):
            print(f"[BIND-WARN] {page}/{name}: {res['warnings']}")
    sc_args = [
        "visual",
        "--no-sync",
        "-p",
        str(REPORT_DIR),
        "set-container",
        name,
        "--page",
        page,
        "--border-show",
        "true" if border_show else "false",
        "--background-show",
        "true" if background_show else "false",
    ]
    if title:
        sc_args += ["--title", title]
    _run_pbi(sc_args)


def _add_header_banner(page: str, heading: str, subtitle: str) -> None:
    """Create a styled header textbox at the top of the page."""
    _run_pbi(
        [
            "visual",
            "--no-sync",
            "-p",
            str(REPORT_DIR),
            "add",
            "--page",
            page,
            "--type",
            "textbox",
            "--name",
            f"{page}_header",
            "--x",
            "16",
            "--y",
            "8",
            "--width",
            "620",
            "--height",
            "44",
        ]
    )
    vpath = REPORT_DIR / "definition" / "pages" / page / "visuals" / f"{page}_header" / "visual.json"
    vdata = json.loads(vpath.read_text(encoding="utf-8"))
    vdata.setdefault("visual", {}).setdefault("objects", {})["general"] = [
        {
            "properties": {
                "paragraphs": [
                    {
                        "textRuns": [
                            {
                                "value": heading,
                                "textStyle": {
                                    "fontFamily": "Segoe UI Semibold",
                                    "fontSize": "15pt",
                                    "color": "#0F5C6E",
                                    "fontWeight": "bold",
                                },
                            }
                        ]
                    },
                    {
                        "textRuns": [
                            {
                                "value": subtitle,
                                "textStyle": {
                                    "fontFamily": "Segoe UI",
                                    "fontSize": "8.5pt",
                                    "color": "#5A6572",
                                },
                            }
                        ]
                    },
                ]
            }
        }
    ]
    vdata["visual"]["visualContainerObjects"] = {
        "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
        "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
        "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
    }
    vpath.write_text(json.dumps(vdata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _add_page_nav(page: str) -> None:
    _add_and_bind(
        page,
        "page_navigator",
        f"{page}_nav",
        x=648,
        y=10,
        w=616,
        h=38,
        title=None,
        border_show=False,
        background_show=False,
    )


def _patch_pbir_schema_compliance() -> None:
    """Fix pbi-cli schema bugs in report.json, bookmarks/*.bookmark.json, and visual titles."""
    defn = REPORT_DIR / "definition"

    # 1. Fix report.json customTheme & RegisteredResources item (type="CustomTheme", valid path, matching name)
    report_json_path = defn / "report.json"
    if report_json_path.exists():
        rdata = json.loads(report_json_path.read_text(encoding="utf-8"))
        theme_filename = THEME_PATH.name
        tc = rdata.setdefault("themeCollection", {})
        if "customTheme" in tc:
            tc["customTheme"]["name"] = theme_filename
            tc["customTheme"]["type"] = "RegisteredResources"
        for pkg in rdata.get("resourcePackages", []):
            if pkg.get("name") == "RegisteredResources":
                pkg["type"] = "RegisteredResources"
                items = pkg.get("items", [])
                for item in items:
                    if item.get("name") == theme_filename:
                        item["type"] = "CustomTheme"
                        item["path"] = theme_filename
        report_json_path.write_text(json.dumps(rdata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Fix bookmarks: explorationState requires "sections": {} per bookmark/2.1.0 schema
    bm_dir = defn / "bookmarks"
    if bm_dir.is_dir():
        for bf in bm_dir.glob("*.bookmark.json"):
            bdata = json.loads(bf.read_text(encoding="utf-8"))
            bdata.setdefault("explorationState", {}).setdefault("sections", {})
            bf.write_text(json.dumps(bdata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Ensure every visual container with a title text explicitly sets show=true
    pages_dir = defn / "pages"
    if pages_dir.is_dir():
        for vfile in pages_dir.rglob("visual.json"):
            vdata = json.loads(vfile.read_text(encoding="utf-8"))
            vco = vdata.get("visual", {}).get("visualContainerObjects", {})
            title_arr = vco.get("title")
            if isinstance(title_arr, list) and title_arr:
                props = title_arr[0].setdefault("properties", {})
                if "text" in props and "show" not in props:
                    props["show"] = {"expr": {"Literal": {"Value": "true"}}}
                    vfile.write_text(json.dumps(vdata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _lit(v: str) -> dict:
    return {"expr": {"Literal": {"Value": v}}}


ROLE_FIXES = {
    # pbi-cli writes role names Power BI Desktop does not recognise
    "scatterChart": {"Details": "Category", "Legend": "Series"},
    "lineStackedColumnComboChart": {"ColumnY": "Y", "LineY": "Y2", "Legend": "Series"},
    "*": {"Legend": "Series"},
}
TYPE_FIXES = {"stackedBarChart": "barChart"}
FORCE_TYPE = {"p3_bar_arab": "barChart"}  # one bar per country coloured by subregion (stacked, not offset)
SORT_DESC = {
    "p1_bar_region": "Latest Avg Adoption (%)",
    "p3_bar_arab": "Latest Avg Adoption (%)",
    "p5_bar_anom": "Anomaly Events",
}
DISPLAY_NAMES = {
    "country_short": "Economy", "region": "Region", "arab_subregion": "Subregion",
    "baseline_2000_pct": "2000 %", "latest_pct": "Latest %", "total_gain_pp": "Gain (pp)",
    "forecast_2030_pct": "2030 Fcst %", "archetype": "Archetype", "latest_year": "Latest Year",
    "covid_velocity_pp_yr": "COVID pp/yr", "years_reported": "Years", "completeness_pct": "Complete %",
}
CARTESIAN = {"lineChart", "barChart", "clusteredBarChart", "clusteredColumnChart", "columnChart", "lineStackedColumnComboChart"}


def _polish_visuals() -> None:
    """Fix role names/types/filters and apply layout + formatting polish to every visual."""
    pages_dir = REPORT_DIR / "definition" / "pages"
    for vfile in pages_dir.rglob("visual.json"):
        d = json.loads(vfile.read_text(encoding="utf-8"))
        name = d["name"]
        v = d["visual"]
        vtype = FORCE_TYPE.get(name, TYPE_FIXES.get(v["visualType"], v["visualType"]))
        v["visualType"] = vtype
        objs = v.setdefault("objects", {})

        # 1. Role renames + drop empty roles
        qs = v.get("query", {}).get("queryState", {})
        fixes = {**ROLE_FIXES["*"], **ROLE_FIXES.get(vtype, {})}
        new_qs = {}
        for role, body in qs.items():
            if not body.get("projections"):
                continue
            new_qs[fixes.get(role, role)] = body
        if qs:
            v["query"]["queryState"] = new_qs

        # 2. Friendly table headers
        if vtype == "tableEx":
            for p in new_qs.get("Values", {}).get("projections", []):
                if p["nativeQueryRef"] in DISPLAY_NAMES:
                    p["displayName"] = DISPLAY_NAMES[p["nativeQueryRef"]]

        # 3. Sort bars descending by their measure
        if name in SORT_DESC:
            v["query"]["sortDefinition"] = {
                "sort": [{
                    "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": SORT_DESC[name]}},
                    "direction": "Descending",
                }],
                "isDefaultSort": True,
            }

        # 4. TopN filter must order by a Measure, not an aggregated column
        for f in d.get("filterConfig", {}).get("filters", []):
            if f.get("type") != "TopN":
                continue
            for src in f["filter"]["From"]:
                sub = src.get("Expression", {}).get("Subquery", {}).get("Query", {})
                for ob in sub.get("OrderBy", []):
                    col = ob["Expression"].get("Aggregation", {}).get("Expression", {}).get("Column")
                    if col:
                        ob["Expression"] = {"Measure": col}

        # 5. Slicers: dropdown, no duplicate header (container title already names it)
        if vtype == "slicer":
            objs["data"] = [{"properties": {"mode": _lit("'Dropdown'")}}]
            objs["header"] = [{"properties": {"show": _lit("false")}}]
            d["position"]["y"], d["position"]["height"] = 58, 50

        # 6. Cards: hide the clipped category label (title shows it)
        if vtype == "card":
            objs["categoryLabels"] = [{"properties": {"show": _lit("false")}}]

        # 7. Cartesian charts: legend explains series, axis titles only add clutter
        if vtype in CARTESIAN:
            objs["valueAxis"] = [{"properties": {"showAxisTitle": _lit("false")}}]
            objs["categoryAxis"] = [{"properties": {"showAxisTitle": _lit("false")}}]

        # 8. Header textbox: fit two lines cleanly without scrollbar
        if name.endswith("_header"):
            d["position"]["y"] = 6
            d["position"]["height"] = 50
            paras = objs["general"][0]["properties"]["paragraphs"]
            paras[0]["textRuns"][0]["textStyle"]["fontSize"] = "13pt"
            paras[1]["textRuns"][0]["textStyle"]["fontSize"] = "8pt"

        if not objs:
            v.pop("objects", None)
        vfile.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _check_page_overlaps() -> list[str]:
    overlaps = []
    pages_dir = REPORT_DIR / "definition" / "pages"
    for pdir in sorted(pages_dir.iterdir()):
        if not pdir.is_dir():
            continue
        vdir = pdir / "visuals"
        if not vdir.is_dir():
            continue
        boxes = []
        for vd in sorted(vdir.iterdir()):
            vj = vd / "visual.json"
            if not vj.exists():
                continue
            d = json.loads(vj.read_text(encoding="utf-8"))
            pos = d.get("position", {})
            boxes.append(
                (
                    vd.name,
                    float(pos.get("x", 0)),
                    float(pos.get("y", 0)),
                    float(pos.get("x", 0)) + float(pos.get("width", 0)),
                    float(pos.get("y", 0)) + float(pos.get("height", 0)),
                )
            )
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                n1, x1a, y1a, x1b, y1b = boxes[i]
                n2, x2a, y2a, x2b, y2b = boxes[j]
                if x1a < x2b - 1 and x1b > x2a + 1 and y1a < y2b - 1 and y1b > y2a + 1:
                    overlaps.append(f"{pdir.name}: {n1} overlaps {n2}")
    return overlaps


def _ensure_table_field_columns(page: str, visual_name: str, fields: list[tuple[str, str, str]]) -> None:
    """Explicitly configure tableEx Values projections preserving Column vs Measure types cleanly."""
    vpath = REPORT_DIR / "definition" / "pages" / page / "visuals" / visual_name / "visual.json"
    d = json.loads(vpath.read_text(encoding="utf-8"))
    projections = []
    for table, prop, kind in fields:
        if kind == "column":
            projections.append(
                {
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": table}},
                            "Property": prop,
                        }
                    },
                    "queryRef": f"{table}.{prop}",
                    "nativeQueryRef": prop,
                }
            )
        else:
            projections.append(
                {
                    "field": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Entity": table}},
                            "Property": prop,
                        }
                    },
                    "queryRef": f"{table}.{prop}",
                    "nativeQueryRef": prop,
                }
            )
    d["visual"]["query"] = {"queryState": {"Values": {"projections": projections}}}
    vpath.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_powerbi_project() -> dict[str, Any]:
    if PBI_ROOT.exists():
        shutil.rmtree(PBI_ROOT)
    PBI_ROOT.mkdir(parents=True, exist_ok=True)

    # 1. Scaffold PBIP + SemanticModel + Report via pbi-cli
    _run_pbi(["report", "create", str(PBI_ROOT), "--name", PROJECT_NAME])

    # Remove blank model.tmdl and write full star-schema TMDL
    _write_tmdl_semantic_model()

    # Validate TMDL via Microsoft's official TmdlSerializer
    tmdl_check = _validate_tmdl_with_microsoft_serializer()
    print(
        f"[PBI-TMDL] Validated via TmdlSerializer: "
        f"{tmdl_check['tables']} tables, {tmdl_check['relationships']} relationships, "
        f"{tmdl_check['measures']} measures"
    )

    # 2. Create & apply Editorial theme
    _write_theme()
    _run_pbi(
        [
            "report",
            "--no-sync",
            "-p",
            str(REPORT_DIR),
            "set-theme",
            "--file",
            str(THEME_PATH),
        ]
    )

    # 3. Add 5 pages (1280x720)
    pages = [
        ("exec_overview", "Executive Overview"),
        ("regional_conv", "Regional & Convergence"),
        ("mena_spotlight", "MENA & Arab World"),
        ("forecast_archetypes", "Archetypes & 2030"),
        ("quality_explorer", "Data Quality & Explorer"),
    ]
    for pid, title in pages:
        _run_pbi(
            [
                "report",
                "--no-sync",
                "-p",
                str(REPORT_DIR),
                "add-page",
                "--display-name",
                title,
                "--name",
                pid,
                "--width",
                "1280",
                "--height",
                "720",
            ]
        )
        _run_pbi(
            [
                "report",
                "--no-sync",
                "-p",
                str(REPORT_DIR),
                "set-background",
                pid,
                "--color",
                "#FAF8F4",
            ]
        )

    # ---------------- PAGE 1: Executive Overview ----------------
    p = "exec_overview"
    _add_header_banner(
        p,
        "Global Internet Adoption Analytics (2000-2024)",
        "World Bank WDI IT.NET.USER.ZS | 210 Economies | Unweighted cross-country metrics",
    )
    _add_page_nav(p)
    _add_and_bind(p, "slicer", "p1_slicer_region", 16, 58, 300, 48, "Region", [{"role": "field", "field": "Dim_Country[region]"}])
    _add_and_bind(p, "slicer", "p1_slicer_tier", 328, 58, 280, 48, "Latest Tier", [{"role": "field", "field": "Dim_Country[adoption_tier_latest]"}])
    _add_and_bind(p, "slicer", "p1_slicer_balanced", 620, 58, 280, 48, "Panel Scope", [{"role": "field", "field": "Dim_Country[balanced_panel_label]"}])
    _add_and_bind(p, "slicer", "p1_slicer_arab", 912, 58, 352, 48, "Arab World Filter", [{"role": "field", "field": "Dim_Country[arab_world_label]"}])

    # 5 KPI cards (y=114..198)
    kpis_p1 = [
        ("p1_kpi_econ", "_Measures[Economies Count]", "Economies"),
        ("p1_kpi_mean", "_Measures[Latest Avg Adoption (%)]", "Latest Mean (%)"),
        ("p1_kpi_med", "_Measures[Latest Median Adoption (%)]", "Latest Median (%)"),
        ("p1_kpi_gain", "_Measures[Median 25-Yr Gain (pp)]", "Median 25-Yr Gain"),
        ("p1_kpi_fc", "_Measures[Forecast 2030 Avg (%)]", "2030 Forecast Mean"),
    ]
    kx = 16
    kw = 240
    gap = 12
    for name, fld, ttl in kpis_p1:
        _add_and_bind(p, "card", name, kx, 114, kw, 84, ttl, [{"role": "field", "field": fld}])
        kx += kw + gap

    # Main visuals (y=208..704)
    _add_and_bind(
        p, "azure_map", "p1_map_world", 16, 208, 616, 496,
        "Global Latest Internet Adoption by Economy",
        [
            {"role": "category", "field": "Dim_Country[country]"},
            {"role": "size", "field": "_Measures[Latest Avg Adoption (%)]"},
        ],
    )
    _add_and_bind(
        p, "line", "p1_line_global", 644, 208, 620, 240,
        "Global Unweighted Mean vs Median Adoption (2000-2024)",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "value", "field": "_Measures[Avg Adoption (%)]"},
            {"role": "value", "field": "_Measures[Median Adoption (%)]"},
        ],
    )
    _add_and_bind(
        p, "clustered_bar", "p1_bar_region", 644, 460, 620, 244,
        "Latest Average Adoption (%) by World Bank Region",
        [
            {"role": "category", "field": "Dim_Country[region]"},
            {"role": "value", "field": "_Measures[Latest Avg Adoption (%)]"},
        ],
    )

    # ---------------- PAGE 2: Regional & Convergence ----------------
    p = "regional_conv"
    _add_header_banner(
        p,
        "Regional Trajectories & Digital Convergence",
        "Testing Beta-Convergence (catch-up) & Sigma-Convergence (P90-P10 dispersion narrowing)",
    )
    _add_page_nav(p)
    _add_and_bind(p, "slicer", "p2_slicer_region", 16, 58, 390, 48, "Region", [{"role": "field", "field": "Dim_Country[region]"}])
    _add_and_bind(p, "slicer", "p2_slicer_arch", 418, 58, 410, 48, "Digital Archetype", [{"role": "field", "field": "Dim_Country[archetype]"}])
    _add_and_bind(p, "slicer", "p2_slicer_balanced", 840, 58, 424, 48, "Panel Scope", [{"role": "field", "field": "Dim_Country[balanced_panel_label]"}])

    _add_and_bind(
        p, "line", "p2_line_regions", 16, 118, 616, 286,
        "Regional Mean Adoption Trajectories (2000-2024)",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "value", "field": "_Measures[Avg Adoption (%)]"},
            {"role": "legend", "field": "Dim_Country[region]"},
        ],
    )
    _add_and_bind(
        p, "scatter", "p2_scatter_beta", 644, 118, 620, 286,
        "Beta-Convergence: 2000 Baseline vs 25-Yr Gain (pp)",
        [
            {"role": "x", "field": "_Measures[Baseline 2000 Avg (%)]"},
            {"role": "y", "field": "_Measures[Avg 25-Yr Gain (pp)]"},
            {"role": "detail", "field": "Dim_Country[country_short]"},
            {"role": "legend", "field": "Dim_Country[region]"},
        ],
    )
    _add_and_bind(
        p, "combo", "p2_combo_sigma", 16, 416, 616, 288,
        "Sigma-Convergence: P90-P10 Gap (Bars) vs Median (Line)",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "column", "field": "_Measures[Digital Divide P90-P10 (pp)]"},
            {"role": "line", "field": "_Measures[Median Adoption (%)]"},
        ],
    )
    _add_and_bind(
        p, "stacked_bar", "p2_stack_tiers", 644, 416, 620, 288,
        "Latest Adoption Tier Mix by Region",
        [
            {"role": "category", "field": "Dim_Country[region]"},
            {"role": "value", "field": "_Measures[Economies Count]"},
            {"role": "legend", "field": "Dim_Country[adoption_tier_latest]"},
        ],
    )

    # ---------------- PAGE 3: MENA & Arab World ----------------
    p = "mena_spotlight"
    _add_header_banner(
        p,
        "MENA & Arab World Spotlight (22 Arab League Economies)",
        "Page filtered to Arab World | Comparing GCC, North Africa & Levant, and Conflict-Affected",
    )
    _add_page_nav(p)
    _run_pbi(
        [
            "filters",
            "--no-sync",
            "-p",
            str(REPORT_DIR),
            "add-categorical",
            "--page",
            p,
            "--table",
            "Dim_Country",
            "--column",
            "arab_world_label",
            "--value",
            "Arab World",
        ]
    )
    _add_and_bind(p, "slicer", "p3_slicer_sub", 16, 58, 380, 48, "Arab Subregion", [{"role": "field", "field": "Dim_Country[arab_subregion]"}])
    _add_and_bind(p, "slicer", "p3_slicer_tier", 408, 58, 380, 48, "Adoption Tier", [{"role": "field", "field": "Dim_Country[adoption_tier_latest]"}])
    _add_and_bind(p, "slicer", "p3_slicer_arch", 800, 58, 464, 48, "Digital Archetype", [{"role": "field", "field": "Dim_Country[archetype]"}])

    kpis_p3 = [
        ("p3_kpi_cnt", "_Measures[Economies Count]", "Arab Economies"),
        ("p3_kpi_avg", "_Measures[Latest Avg Adoption (%)]", "Arab Mean (%)"),
        ("p3_kpi_gain", "_Measures[Median 25-Yr Gain (pp)]", "Median 25-Yr Gain"),
        ("p3_kpi_fc", "_Measures[Forecast 2030 Avg (%)]", "2030 Forecast Mean"),
    ]
    kx3 = 16
    kw3 = 303
    for name, fld, ttl in kpis_p3:
        _add_and_bind(p, "card", name, kx3, 114, kw3, 84, ttl, [{"role": "field", "field": fld}])
        kx3 += kw3 + 12

    _add_and_bind(
        p, "clustered_bar", "p3_bar_arab", 16, 208, 560, 496,
        "Latest Internet Adoption (%) Across Arab Economies",
        [
            {"role": "category", "field": "Dim_Country[country_short]"},
            {"role": "value", "field": "_Measures[Latest Avg Adoption (%)]"},
            {"role": "legend", "field": "Dim_Country[arab_subregion]"},
        ],
    )
    _add_and_bind(
        p, "line", "p3_line_sub", 588, 208, 676, 240,
        "Arab Subregion Trajectories (2000-2024)",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "value", "field": "_Measures[Avg Adoption (%)]"},
            {"role": "legend", "field": "Dim_Country[arab_subregion]"},
        ],
    )
    _add_and_bind(p, "table", "p3_table_arab", 588, 460, 676, 244, "Arab World Country Scorecard")
    _ensure_table_field_columns(
        p,
        "p3_table_arab",
        [
            ("Dim_Country", "country_short", "column"),
            ("Dim_Country", "arab_subregion", "column"),
            ("Dim_Country", "baseline_2000_pct", "column"),
            ("Dim_Country", "latest_pct", "column"),
            ("Dim_Country", "total_gain_pp", "column"),
            ("Dim_Country", "forecast_2030_pct", "column"),
            ("Dim_Country", "archetype", "column"),
        ],
    )

    # ---------------- PAGE 4: Archetypes & 2030 Forecast ----------------
    p = "forecast_archetypes"
    _add_header_banner(
        p,
        "Digital Archetypes & Bounded Logistic 2030 Forecasts",
        "K-Means Trajectory Clusters (k=4) | Logistic S-Curve strictly bounded to [0%, 100%]",
    )
    _add_page_nav(p)
    _add_and_bind(p, "slicer", "p4_slicer_region", 16, 58, 410, 48, "Region", [{"role": "field", "field": "Dim_Country[region]"}])
    _add_and_bind(p, "slicer", "p4_slicer_arch", 438, 58, 410, 48, "Digital Archetype", [{"role": "field", "field": "Dim_Country[archetype]"}])
    _add_and_bind(p, "slicer", "p4_slicer_model", 860, 58, 404, 48, "Forecast Model", [{"role": "field", "field": "Dim_Country[forecast_model]"}])

    _add_and_bind(
        p, "line", "p4_line_fc", 16, 118, 720, 286,
        "Actual (2000-2024) + Logistic Forecast (2025-2030) by Region",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "value", "field": "_Measures[Actual + Forecast (%)]"},
            {"role": "legend", "field": "Dim_Country[region]"},
        ],
    )
    _add_and_bind(
        p, "donut", "p4_donut_arch", 748, 118, 516, 286,
        "Economies by Digital Archetype",
        [
            {"role": "category", "field": "Dim_Country[archetype]"},
            {"role": "value", "field": "_Measures[Economies Count]"},
        ],
    )
    _add_and_bind(
        p, "clustered_column", "p4_col_arch_fc", 16, 416, 616, 288,
        "Latest vs 2030 Forecast Mean (%) by Archetype",
        [
            {"role": "category", "field": "Dim_Country[archetype]"},
            {"role": "value", "field": "_Measures[Latest Avg Adoption (%)]"},
            {"role": "value", "field": "_Measures[Forecast 2030 Avg (%)]"},
        ],
    )
    _add_and_bind(
        p, "matrix", "p4_matrix_reg_arch", 644, 416, 620, 288,
        "Region x Archetype (Count & 2030 Mean %)",
        [
            {"role": "row", "field": "Dim_Country[region]"},
            {"role": "column", "field": "Dim_Country[archetype]"},
            {"role": "value", "field": "_Measures[Economies Count]"},
            {"role": "value", "field": "_Measures[Forecast 2030 Avg (%)]"},
        ],
    )

    # ---------------- PAGE 5: Data Quality & Explorer ----------------
    p = "quality_explorer"
    _add_header_banner(
        p,
        "Data Quality Audit, Anomalies & Country Explorer",
        "Missing-year coverage, consecutive YoY shocks (<= -5pp / >= +15pp), and full table",
    )
    _add_page_nav(p)
    _add_and_bind(p, "slicer", "p5_slicer_region", 16, 58, 410, 48, "Region", [{"role": "field", "field": "Dim_Country[region]"}])
    _add_and_bind(p, "slicer", "p5_slicer_balanced", 438, 58, 410, 48, "Panel Scope", [{"role": "field", "field": "Dim_Country[balanced_panel_label]"}])
    _add_and_bind(p, "slicer", "p5_slicer_anom", 860, 58, 404, 48, "Anomaly Type", [{"role": "field", "field": "Fact_Anomalies[anomaly_type]"}])

    kpis_p5 = [
        ("p5_kpi_obs", "_Measures[Observations Count]", "Total Observations"),
        ("p5_kpi_comp", "_Measures[Data Completeness (%)]", "Completeness (%)"),
        ("p5_kpi_stale", "_Measures[Stale Economies (<2024)]", "Stale (<2024)"),
        ("p5_kpi_anom", "_Measures[Anomaly Events]", "Anomaly Events"),
    ]
    kx5 = 16
    kw5 = 303
    for name, fld, ttl in kpis_p5:
        _add_and_bind(p, "card", name, kx5, 114, kw5, 84, ttl, [{"role": "field", "field": fld}])
        kx5 += kw5 + 12

    _add_and_bind(
        p, "clustered_column", "p5_col_cov", 16, 208, 616, 224,
        "Reporting Economies per Year (2000-2024)",
        [
            {"role": "category", "field": "Dim_Year[year]"},
            {"role": "value", "field": "_Measures[Reporting Countries]"},
        ],
    )
    _add_and_bind(
        p, "clustered_bar", "p5_bar_anom", 644, 208, 620, 224,
        "Top Economies by Detected Anomaly Events",
        [
            {"role": "category", "field": "Dim_Country[country_short]"},
            {"role": "value", "field": "_Measures[Anomaly Events]"},
        ],
    )
    _run_pbi(
        [
            "filters",
            "--no-sync",
            "-p",
            str(REPORT_DIR),
            "add-topn",
            "--page",
            p,
            "--visual",
            "p5_bar_anom",
            "--table",
            "Dim_Country",
            "--column",
            "country_short",
            "--n",
            "12",
            "--order-by-table",
            "_Measures",
            "--order-by-column",
            "Anomaly Events",
        ]
    )

    _add_and_bind(p, "table", "p5_table_explorer", 16, 444, 1248, 260, "Complete 210-Economy Explorer")
    _ensure_table_field_columns(
        p,
        "p5_table_explorer",
        [
            ("Dim_Country", "country_short", "column"),
            ("Dim_Country", "region", "column"),
            ("Dim_Country", "archetype", "column"),
            ("Dim_Country", "latest_year", "column"),
            ("Dim_Country", "latest_pct", "column"),
            ("Dim_Country", "total_gain_pp", "column"),
            ("Dim_Country", "covid_velocity_pp_yr", "column"),
            ("Dim_Country", "forecast_2030_pct", "column"),
            ("Dim_Country", "years_reported", "column"),
            ("Dim_Country", "completeness_pct", "column"),
        ],
    )

    # 4. Add 3 executive bookmarks
    for bm_name, bm_page in [
        ("Executive Default", "exec_overview"),
        ("MENA Focus", "mena_spotlight"),
        ("2030 Outlook", "forecast_archetypes"),
    ]:
        _run_pbi(["bookmarks", "--no-sync", "-p", str(REPORT_DIR), "add", "--display-name", bm_name, "--page", bm_page])

    # 5. Apply conditional formatting on Page 1 regional bar chart (gradient accent)
    _run_pbi(
        [
            "format",
            "--report-path",
            str(REPORT_DIR),
            "background-gradient",
            "p1_bar_region",
            "--page",
            "exec_overview",
            "--input-table",
            "Dim_Country",
            "--input-column",
            "latest_pct",
            "--min-color",
            "#FAF8F4",
            "--max-color",
            "#E6F1F3",
        ],
        check=False,
    )

    # 5b. Fix pbi-cli PBIR schema bugs & polish visuals + sync updated theme file
    _patch_pbir_schema_compliance()
    _polish_visuals()
    reg_theme = REPORT_DIR / "StaticResources" / "RegisteredResources" / THEME_PATH.name
    if reg_theme.parent.is_dir():
        shutil.copy2(THEME_PATH, reg_theme)

    # 6. Validate PBIR structure, bindings, schema, and overlaps
    cli_val = _run_pbi(["--json", "report", "-p", str(REPORT_DIR), "validate"])
    cli_val_json = json.loads(cli_val.stdout)
    full_val = validate_report_full(REPORT_DIR / "definition")
    binding_warnings = validate_bindings_against_model(
        REPORT_DIR / "definition", tmdl_check["model_tables_list"]
    )
    overlaps = _check_page_overlaps()

    result = {
        "pbip_file": str(PBIP_FILE),
        "cli_valid": cli_val_json.get("valid", False),
        "cli_errors": cli_val_json.get("errors", []),
        "full_valid": full_val.get("valid", False),
        "full_errors": full_val.get("errors", []),
        "full_warnings": full_val.get("warnings", []),
        "binding_warnings": [
            {"file": w.file, "message": w.message} for w in binding_warnings
        ],
        "overlaps": overlaps,
        "tmdl": {
            "tables": tmdl_check["tables"],
            "relationships": tmdl_check["relationships"],
            "measures": tmdl_check["measures"],
        },
        "pages": len(pages),
    }

    print(
        f"[PBI-REPORT] valid={result['cli_valid']} | full_valid={result['full_valid']} | "
        f"pages={result['pages']} | errors={len(result['cli_errors']) + len(result['full_errors'])} | "
        f"binding_warnings={len(result['binding_warnings'])} | overlaps={len(overlaps)}"
    )
    if result["overlaps"]:
        print("OVERLAPS:", result["overlaps"])
    if result["full_errors"]:
        print("FULL ERRORS:", result["full_errors"])
    if result["binding_warnings"]:
        print("BINDING WARNINGS:", result["binding_warnings"])
    return result


if __name__ == "__main__":
    build_powerbi_project()
