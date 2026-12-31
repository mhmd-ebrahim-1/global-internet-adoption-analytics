"""Programmatically build and execute notebooks/01_end_to_end_analysis.ipynb."""

from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parent.parent
NB_PATH = ROOT / "notebooks" / "01_end_to_end_analysis.ipynb"


def build_and_execute_notebook() -> Path:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }

    cells = [
        new_markdown_cell(
            "# Global Internet Adoption Analytics (2000–2024 & 2030 Forecast)\n\n"
            "**Source:** World Bank World Development Indicators (`IT.NET.USER.ZS`) — *Individuals using the Internet (% of population)*\n\n"
            "> **Methodological Note:** The source CSV does not include country population weights. "
            "All cross-country averages and medians in this notebook are therefore **unweighted economy-level metrics** "
            "(one vote per economy), supplemented by a balanced-panel check (`n = 173`) to verify missingness bias.\n\n"
            "### Companion Deliverables in This Project\n"
            "- **Power BI Dashboard (PBIP/TMDL/PBIR):** `powerbi/GlobalInternetAdoption.pbip` (5 pages, 29 DAX measures, 6 star-schema tables)\n"
            "- **SQLite Analytical Warehouse:** `data/warehouse.db` + `sql/analytical_queries.sql` (10 CTE/window queries)\n"
            "- **Formula-Driven Excel Workbook:** `outputs/excel/Global_Internet_Adoption_Analytics.xlsx` (5 sheets, 1,488 verified formulas)\n"
            "- **Interactive Bilingual HTML Dashboard:** `outputs/dashboard/index.html` (EN / AR RTL, Plotly map, Chart.js)\n"
            "- **High-Resolution Static Figures:** `outputs/figures/` (8 PNGs at 300 DPI)"
        ),
        new_code_cell(
            "import json, sqlite3\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "from IPython.display import display, Image\n\n"
            "ROOT = Path('..').resolve() if Path('.').resolve().name == 'notebooks' else Path('.').resolve()\n"
            "PROCESSED = ROOT / 'data' / 'processed'\n"
            "summary = json.loads((PROCESSED / 'analytics_summary.json').read_text(encoding='utf-8'))\n"
            "df = pd.read_csv(PROCESSED / 'internet_enriched.csv')\n"
            "cs = pd.read_csv(PROCESSED / 'country_summary.csv')\n"
            "print('Rows:', len(df), '| Economies:', cs['country_code'].nunique(), '| Years:', df['year'].min(), '-', df['year'].max())"
        ),
        new_markdown_cell("## 1. Data Profiling & Quality Audit"),
        new_code_cell(
            "m = summary['metadata']\n"
            "pd.DataFrame([m]).T.rename(columns={0: 'Value'})"
        ),
        new_markdown_cell("## 2. SQL Warehouse Analytical Queries\nExecuting key CTE & window-function views from `data/warehouse.db`."),
        new_code_cell(
            "sql_res = json.loads((PROCESSED / 'sql_results.json').read_text(encoding='utf-8'))\n"
            "print('=== Regional Snapshot (2024) ===')\n"
            "display(pd.DataFrame(sql_res['regional_snapshot_2024']))\n"
            "print('=== Fastest 25-Year Improvers (2000 → 2024) ===')\n"
            "display(pd.DataFrame(sql_res['fastest_25yr_improvers']).head(10))"
        ),
        new_markdown_cell("## 3. Statistical Convergence & Hypothesis Tests"),
        new_code_cell(
            "beta = summary['beta_convergence']['2000_2024']\n"
            "kw = summary['hypothesis_tests']['kruskal_wallis_regions']['latest_all_economies']\n"
            "wx = summary['hypothesis_tests']['wilcoxon_covid_acceleration']\n"
            "print(f\"Beta-convergence (2000-2024, n={beta['n_countries']}): slope={beta['slope']}, R^2={beta['r_squared']}, p={beta['p_value']:.3e}\")\n"
            "print(f\"Kruskal-Wallis (7 regions, n={kw['n_countries']}): H={kw['h_statistic']}, p={kw['p_value']:.3e}, epsilon^2={kw['epsilon_squared']}\")\n"
            "print(f\"Wilcoxon COVID velocity (n={wx['n_countries']}): pre={wx['pre_covid_median_pp_yr']} vs covid={wx['covid_median_pp_yr']} pp/yr, W={wx['w_statistic']}, p={wx['p_value']:.4f}, accelerated={wx['pct_accelerated']}%\")"
        ),
        new_markdown_cell("## 4. K-Means Digital Transformation Archetypes (k=4)"),
        new_code_cell(
            "ci = summary['cluster_info']\n"
            "print('Silhouette scores (k=3..6):', ci['silhouette_scores'])\n"
            "display(pd.DataFrame(ci['profiles']).drop(columns=['regional_counts']))"
        ),
        new_markdown_cell("## 5. Bounded Logistic S-Curve Forecasting & 2020–2024 Holdout Backtest"),
        new_code_cell(
            "bt = summary['backtest']\n"
            "print(f\"Backtest ({bt['train_period']} -> {bt['test_period']}, n={bt['n_economies_tested']} economies, {bt['n_eval_points']} points)\")\n"
            "display(pd.DataFrame([{'Model': 'Logistic S-Curve', **bt['logistic']}, {'Model': 'Linear OLS (10-yr)', **bt['linear_ols_10yr']}]))\n"
            "print('2030 Global Unweighted Mean Forecast:', summary['kpis']['forecast_2030_global_mean'], '%')\n"
            "print('2030 Arab World Unweighted Mean Forecast:', summary['kpis']['forecast_2030_arab_mean'], '%')\n"
            "print('2030 Egypt Forecast:', summary['kpis']['forecast_2030_egypt'], '%')"
        ),
        new_markdown_cell("## 6. MENA & Arab World Leaderboard (22 Arab League Economies)"),
        new_code_cell(
            "arab = cs[cs['is_arab_world'] == 1][['country_short','arab_subregion','latest_year','baseline_2000_pct','latest_pct','total_gain_pp','forecast_2030_pct','archetype']]\n"
            "display(arab.sort_values('latest_pct', ascending=False).reset_index(drop=True))"
        ),
        new_markdown_cell("## 7. Visual Gallery (Selected 300 DPI Charts)"),
        new_code_cell(
            "for name in ['01_global_trajectory_and_divide.png', '02_regional_trajectories.png', '06_mena_arab_world_spotlight.png', '08_logistic_forecasts_2030.png']:\n"
            "    p = ROOT / 'outputs' / 'figures' / name\n"
            "    print(name)\n"
            "    display(Image(filename=str(p), width=900))"
        ),
        new_markdown_cell(
            "## 8. Key Takeaways & Strategic Recommendations\n"
            "1. **Global surge with left-skewed divide:** Unweighted global mean climbed from **8.8%** (2000) to **72.9%** (2024), while the median reached **82.4%** — showing that a cluster of fragile and low-income economies pulls down the mean.\n"
            "2. **Relative inequality plummeted (Gini 0.70 → 0.19):** However, absolute P90–P10 spreads peaked around 2013–2015 (~79 pp) before narrowing to **64.3 pp** in 2024.\n"
            "3. **Honest COVID-19 finding:** At the unweighted country level, median annual velocity in 2019–2021 was **not** significantly different from 2017–2019 (`Wilcoxon p = 0.825`), proving why rigorous statistical testing beats headline assumptions.\n"
            "4. **Three-speed Arab World:** GCC economies are near-universal (95–100%), North Africa & Levant surged (e.g., Egypt reached 74.6% in 2024), while conflict-affected states face both low adoption and stale reporting.\n"
            "5. **Actionable policy priority:** Target last-mile mobile broadband affordability, rural electrification, and open-data statistical reporting in the 38 `Persistently Underserved` economies and 29 stale-reporting countries."
        ),
    ]
    nb.cells = cells

    nbformat.write(nb, NB_PATH)
    client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(NB_PATH.parent)}})
    client.execute()
    nbformat.write(nb, NB_PATH)
    print(f"[NOTEBOOK] Executed and saved {NB_PATH.name} ({NB_PATH.stat().st_size // 1024} KB)")
    return NB_PATH


if __name__ == "__main__":
    build_and_execute_notebook()
