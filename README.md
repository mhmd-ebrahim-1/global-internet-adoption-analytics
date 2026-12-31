# 🌐 Global Internet Adoption Analytics (2000–2024 & 2030 Forecast)

![Python](https://img.shields.io/badge/Python-3.13-0F5C6E?style=flat-square&logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-Star%20Schema-2E7D6B?style=flat-square&logo=sqlite&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-K--Means%20Clustering-D98A2B?style=flat-square)
![Tests](https://img.shields.io/badge/Pytest-7%2F7%20Passing-2E7D6B?style=flat-square)

An **end-to-end Data Analytics & Business Intelligence** project analyzing **World Bank WDI (`IT.NET.USER.ZS`)** — *Individuals using the Internet (% of population)* — across **210 economies** and **25 years (2000–2024, 4,885 observations)**, culminating in a **5-page Power BI PBIP/TMDL/PBIR dashboard**, an **interactive bilingual (EN / عربي RTL) HTML web dashboard**, a **formula-driven Excel workbook**, a **SQLite analytical warehouse**, **8 publication-grade figures**, and **bounded Logistic S-Curve forecasts to 2030**.

---

## 🧭 End-to-End Architecture

```mermaid
flowchart LR
    A["Raw CSV<br/>4,885 rows · 210 economies"] --> B["ETL & Region Map<br/>src/etl.py · src/regions.py"]
    B --> C["SQLite Warehouse<br/>5 Tables · 3 Views · 10 SQL Queries"]
    B --> D["Statistical & ML Engine<br/>Convergence · Tests · K-Means (k=4)"]
    D --> E["Bounded Logistic S-Curve<br/>2025–2030 Forecasts & Backtest"]
    E --> F["Power BI (.pbip)<br/>6-Table TMDL · 29 DAX · 5 Pages"]
    E --> G["HTML Dashboard (EN/AR)<br/>Plotly Choropleth + Chart.js"]
    E --> H["Excel Workbook (.xlsx)<br/>5 Sheets · 1,488 Live Formulas"]
    E --> I["8 Editorial Charts (300 DPI)<br/>+ Executed Jupyter Notebook"]
```

---

## 📦 Project Deliverables

| Deliverable | Location | Highlights |
|---|---|---|
| **Power BI Dashboard (PBIP/TMDL/PBIR)** | [`powerbi/GlobalInternetAdoption.pbip`](powerbi/GlobalInternetAdoption.pbip) | **5 interactive pages** (`1280×720`), **6-table Star Schema**, **6 relationships**, **29 DAX measures**, custom editorial theme, **3 bookmarks**. Validated against Microsoft `TmdlSerializer` & official PBIR JSON schemas (`0` errors). |
| **Interactive Bilingual HTML Dashboard** | [`outputs/dashboard/index.html`](outputs/dashboard/index.html) | Single-file standalone web app (`423 KB`) with instant **EN / عربي (RTL)** toggle, animated **2000–2024 World Choropleth Map** (Plotly.js), Chart.js analytical charts, searchable/sortable table & CSV export. |
| **Formula-Driven Excel Workbook** | [`outputs/excel/Global_Internet_Adoption_Analytics.xlsx`](outputs/excel/Global_Internet_Adoption_Analytics.xlsx) | 5 sheets (`Executive_Summary`, `Regional_Trends`, `Country_Summary`, `MENA_Spotlight`, `Clean_Data`), **1,488 live Excel formulas** (`0` errors verified via LibreOffice), native line & bar charts. |
| **SQLite Analytical Warehouse** | [`data/warehouse.db`](data/warehouse.db) & [`sql/`](sql/analytical_queries.sql) | Normalized star schema (`dim_country`, `dim_year`, `fact_internet_adoption`, `fact_forecasts_2030`, `fact_anomalies`), 3 views, and 10 CTE/window-function analytical queries. |
| **8 High-Resolution Static Figures** | [`outputs/figures/`](outputs/figures/) | Editorial `300 DPI` matplotlib visualizations reviewed for zero label overlap. |
| **Executed Jupyter Notebook** | [`notebooks/01_end_to_end_analysis.ipynb`](notebooks/01_end_to_end_analysis.ipynb) | Full narrative walkthrough importing directly from `src/` with saved outputs and charts. |
| **Executive Analytical Report** | [`outputs/reports/executive_report.md`](outputs/reports/executive_report.md) | Complete statistical synthesis, methodology, and policy recommendations (EN + AR). |
| **Automated Test Suite** | [`tests/test_pipeline.py`](tests/test_pipeline.py) | Verifies ETL invariants, SQLite views, forecast `[0, 100]` bounds, 8 PNGs, Excel formula integrity, HTML/JS validity, and Power BI TMDL/PBIR schema compliance (`7/7 passing`). |

---

## 📊 Key Findings & Statistical Rigor

> **Methodological Transparency:** The source dataset contains no population column; therefore, all cross-country averages, medians, and dispersion metrics are **unweighted economy-level statistics** (each economy weighted equally). A balanced-panel robustness check (`n = 173` economies spanning `2000–2024` with `>=20` observations) yields a 2024 mean of **`72.82%`** vs **`72.89%`** for all reporting economies, confirming negligible composition bias.

| Metric | 2000 | 2024 / Latest | 2030 Forecast | Statistical Evidence |
|---|---:|---:|---:|---|
| **Global Unweighted Mean** | `8.73%` | **`72.89%`** | **`82.76%`** | Nearly **9×** expansion (`balanced panel = 72.82%`) |
| **Global Unweighted Median** | `2.32%` | **`82.44%`** | — | `9.55 pp` above mean (left-skewed tail of fragile states) |
| **Cross-Country Gini / P90–P10** | `0.701` / `30.9 pp` | `0.182` / `64.4 pp` | — | Relative inequality collapsed; absolute gap narrowed after 2015 |
| **β-Convergence (2010–2024)** | — | — | — | Significant catch-up: `slope = -0.321`, `R² = 0.236`, `p = 7.21e-12` (`n = 177`) |
| **Regional Divide (7 WB Regions)** | — | `41.3%` to `94.5%` | `50.6%` to `96.7%` | Kruskal-Wallis `H = 106.55`, `p = 1.08e-20`, `ε² = 0.495` |
| **COVID-19 Velocity Test** | — | — | — | Paired Wilcoxon (`2019–21` vs `2017–19`, `n = 176`): `p = 0.825` (no uniform global acceleration) |
| **Arab World (22 Economies)** | — | **`71.84%`** (`79.11%` in 2024) | **`87.74%`** | GCC `98.85%` · NA & Levant `72.62%` (**Egypt `74.65%` → `91.34%`**) · Conflict `43.54%` |
| **2020–2024 Holdout Backtest** | — | — | — | **Logistic RMSE `8.39`** (`0% >100%`) vs Linear OLS RMSE `10.13` (`12.75% >100%`) |

---

## 🖼️ Visual Gallery

### 1. Global Trajectory, Digital Divide & Panel Coverage (2000–2024)
![Global Trajectory and Divide](outputs/figures/01_global_trajectory_and_divide.png)

### 2. Regional Trajectories Across 7 World Bank Regions
![Regional Trajectories](outputs/figures/02_regional_trajectories.png)

### 3. σ-Convergence (Gini & P90–P10) and β-Convergence (Catch-Up Growth)
![Sigma and Beta Convergence](outputs/figures/03_sigma_beta_convergence.png)

### 4. Top 12 Fastest 25-Year Climbers vs Bottom 10 Economies
![Top Movers and Laggards](outputs/figures/04_top_movers_and_laggards.png)

### 5. K-Means Digital Transformation Archetypes (`k = 4`, Silhouette = `0.397`)
![Trajectory Clusters](outputs/figures/05_trajectory_clusters.png)

### 6. MENA & Arab World Spotlight (22 Arab League Economies)
![MENA and Arab World Spotlight](outputs/figures/06_mena_arab_world_spotlight.png)

### 7. Data Quality Audit: Extreme YoY Shocks & Regional Completeness (`93.05%`)
![Anomalies and Data Coverage](outputs/figures/07_anomalies_and_data_coverage.png)

### 8. Bounded Logistic S-Curve Forecasts (2025–2030) & Holdout Backtest
![Logistic Forecasts 2030](outputs/figures/08_logistic_forecasts_2030.png)

---

## 📊 Power BI Dashboard (`GlobalInternetAdoption.pbip`)

Built natively using **TMDL** (Tabular Model Definition Language) and **PBIR** (Enhanced Report Format) with 5 analytical pages:

1. **Executive Overview** — World Azure Map, Global Mean vs Median trend, Regional comparison bar chart, 5 KPI cards, 4 interactive slicers.
2. **Regional & Convergence** — 7-region trajectory curves, β-convergence scatter (`2000 Baseline` vs `25-Yr Gain`), σ-convergence combo chart (`P90–P10 Gap` vs `Median`), and Adoption Tier mix.
3. **MENA & Arab World** — Page-filtered to the 22 Arab League economies, color-coded by `GCC`, `North Africa & Levant`, and `Conflict-Affected`, plus full scorecard table.
4. **Archetypes & 2030** — Actual (`2000–2024`) + Logistic Forecast (`2025–2030`), K-Means Donut breakdown, Archetype comparison columns, and Region × Archetype matrix.
5. **Data Quality & Explorer** — Reporting coverage by year, Top 12 anomaly economies (`<= -5pp` or `>= +15pp`), completeness KPIs, and full 210-economy searchable table.

### Opening in Power BI Desktop
1. Clone the repository and (if cloned to a path other than `D:\Downloads\wb-internet-analysis`) run `python -m src.run_pipeline` once so Power Query M file paths in TMDL match your local machine.
2. Open **`powerbi/GlobalInternetAdoption.pbip`** in **Power BI Desktop**.
3. Click **Refresh** once on the Home ribbon to load the processed CSVs.

---

## 🗂️ Repository Structure

```text
wb-internet-analysis/
├── data/
│   ├── raw/wb-internet-filtered.csv              # Source World Bank dataset (4,885 rows)
│   ├── processed/                                # Enriched panel, summaries, forecasts, SQL JSON
│   └── warehouse.db                              # SQLite star-schema analytical database
├── sql/
│   ├── warehouse_schema.sql                      # 5 tables + 3 analytical views
│   └── analytical_queries.sql                    # 10 CTE & window-function queries
├── src/
│   ├── regions.py                                # 100% ISO-3 mapping (7 WB regions + 22 Arab League)
│   ├── etl.py                                    # Ingestion, validation, YoY gaps, SQLite build
│   ├── analysis.py                               # Convergence, Kruskal-Wallis, Wilcoxon, K-Means
│   ├── forecasting.py                            # Bounded Logistic S-Curve + 2020–2024 backtest
│   ├── charts.py                                 # 8 editorial 300 DPI PNG visualizations
│   ├── build_excel.py                            # 5-sheet workbook (1,488 formulas, LibreOffice verified)
│   ├── build_dashboard.py                        # Bilingual EN/AR standalone HTML dashboard
│   ├── build_powerbi.py                          # Power BI PBIP/TMDL/PBIR builder & schema validator
│   ├── build_notebook.py                         # Programmatic Jupyter builder & executor
│   └── run_pipeline.py                           # Single-command end-to-end orchestrator
├── powerbi/
│   ├── GlobalInternetAdoption.pbip               # Power BI Project entry file
│   ├── GlobalInternetAdoption.SemanticModel/     # Star-schema TMDL tables, relationships & 29 measures
│   ├── GlobalInternetAdoption.Report/            # 5-page PBIR report + custom editorial theme
│   └── theme/editorial_worldbank_theme.json
├── notebooks/
│   └── 01_end_to_end_analysis.ipynb              # Executed analytical notebook
├── outputs/
│   ├── figures/                                  # 8 high-DPI PNG charts
│   ├── excel/Global_Internet_Adoption_Analytics.xlsx
│   ├── dashboard/index.html                      # Standalone interactive EN/AR dashboard
│   └── reports/executive_report.md
├── tests/
│   └── test_pipeline.py                          # 7 automated verification tests
├── requirements.txt
└── README.md
```

---

## ⚡ Quickstart

```bash
pip install -r requirements.txt

# Run full end-to-end pipeline (ETL → SQL → Stats/ML → Forecasts → Charts → Excel → HTML → Power BI)
python -m src.run_pipeline

# Execute Jupyter Notebook
python -m src.build_notebook

# Run automated verification suite
pytest -v tests/test_pipeline.py
```

---

## 🇸🇦 ملخص تنفيذي بالعربية

- **نمو عالمي يقترب من 9 أضعاف:** ارتفع المتوسط العالمي غير الموزون لاستخدام الإنترنت من **8.73%** (2000) إلى **72.89%** (2024)، فيما وصل الوسيط إلى **82.44%**، مع توقع بلوغ المتوسط **82.76%** بحلول عام **2030**.
- **التقارب وعدم المساواة:** انخفض معامل جيني من **0.701** إلى **0.182**، وظهرت علاقة تقارب واضحة منذ 2010 (`p = 7.21e-12`)، بينما تستمر الفجوة الإقليمية الحادة (`Kruskal-Wallis p = 1.08e-20`).
- **اختبار موضوعي لفترة كورونا:** بمقارنة سرعة النمو السنوية (2019–2021 مقابل 2017–2019 عبر 176 دولة)، لم يظهر تسارع عالمي موحد على مستوى الدول غير الموزونة (`Wilcoxon p = 0.825`).
- **العالم العربي بثلاث سرعات:** دول الخليج عند **98.85%** (السعودية الأسرع نمواً عالمياً خلال 25 عاماً بـ `+97.8 pp`)، شمال أفريقيا والشام عند **72.62%** (مصر **74.65%** وتوقع **91.34%** بحلول 2030)، والدول المتأثرة بالنزاعات عند **43.54%**.
- **تفوّق التنبؤ اللوجستي:** في الاختبار الخلفي (2020–2024)، حقق نموذج المنحنى اللوجستي خطأً أقل (`RMSE = 8.39` مقابل `10.13` للانحدار الخطي) مع `0%` توقعات غير منطقية تتجاوز 100%.
