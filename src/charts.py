"""Generate 8 publication-grade 300 DPI editorial charts in outputs/figures/."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from src.regions import REGION_COLORS, WB_REGIONS

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "outputs" / "figures"

PAPER = "#FAF8F4"
CARD = "#FFFFFF"
INK = "#14191F"
MUTED = "#5A6572"
GRID = "#E2DDD3"
TEAL = "#0F5C6E"
VERM = "#C84B31"
SAGE = "#2E7D6B"
OCHRE = "#D98A2B"
FOOTER = "Source: World Bank WDI (IT.NET.USER.ZS), 2000–2024  |  Unweighted cross-country metrics"


def _apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "savefig.facecolor": PAPER,
            "axes.edgecolor": "#CFC8BC",
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.7,
            "grid.alpha": 0.85,
            "font.family": "DejaVu Sans",
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "legend.frameon": False,
        }
    )


def _header(fig: plt.Figure, title: str, subtitle: str) -> None:
    fig.text(0.055, 0.945, title, fontsize=15.5, fontweight="bold", color=INK)
    fig.text(0.055, 0.905, subtitle, fontsize=10, color=MUTED)
    fig.text(0.055, 0.02, FOOTER, fontsize=8.2, color=MUTED, style="italic")


def _deoverlap_y(items: list[tuple[str, float, str]], min_gap: float = 4.2, ymin: float = 8.0, ymax: float = 99.0) -> list[tuple[str, float, float, str]]:
    """Adjust y-positions of end-labels vertically so no two labels collide."""
    srt = sorted(items, key=lambda t: t[1])
    ys = [t[1] for t in srt]
    for i in range(1, len(ys)):
        if ys[i] - ys[i - 1] < min_gap:
            ys[i] = ys[i - 1] + min_gap
    if ys and ys[-1] > ymax:
        shift = ys[-1] - ymax
        ys = [y - shift for y in ys]
        for i in range(len(ys) - 2, -1, -1):
            if ys[i + 1] - ys[i] < min_gap:
                ys[i] = ys[i + 1] - min_gap
    ys = [max(ymin, y) for y in ys]
    return [(srt[i][0], srt[i][1], ys[i], srt[i][2]) for i in range(len(srt))]


def chart_01_global(summary: dict) -> None:
    ga = pd.DataFrame(summary["global_annual"])
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11.5, 7.2), gridspec_kw={"height_ratios": [3.2, 1]}, sharex=True
    )
    fig.subplots_adjust(left=0.075, right=0.95, top=0.85, bottom=0.10, hspace=0.14)

    ax1.axvspan(2019.7, 2021.3, color="#E9DFD3", alpha=0.65, zorder=0)
    ax1.text(2020.5, 97, "COVID-19\n2020–21", fontsize=8, ha="center", va="top", color="#7A5B47")

    ax1.fill_between(
        ga["year"], ga["p10_all"], ga["p90_all"], color=TEAL, alpha=0.12, label="P10–P90 spread (all economies)"
    )
    ax1.plot(ga["year"], ga["mean_all"], color=TEAL, lw=2.6, label=f"Unweighted Mean (2024: {ga['mean_all'].iloc[-1]:.1f}%)")
    ax1.plot(ga["year"], ga["median_all"], color=VERM, lw=2.3, ls="-", label=f"Median (2024: {ga['median_all'].iloc[-1]:.1f}%)")
    ax1.plot(ga["year"], ga["mean_balanced"], color=SAGE, lw=1.8, ls="--", label=f"Balanced Panel Mean (n={ga['n_balanced'].iloc[0]})")

    ax1.set_ylim(-2, 102)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_ylabel("Internet Users (% of Population)")
    ax1.legend(loc="upper left", fontsize=9)

    ax2.bar(ga["year"], ga["n_all"], color="#9AAAB3", width=0.72, label="All reporting")
    ax2.axhline(ga["n_balanced"].iloc[0], color=SAGE, ls="--", lw=1.4, label=f"Balanced panel ({ga['n_balanced'].iloc[0]})")
    ax2.set_ylim(140, 222)
    ax2.set_ylabel("Economies")
    ax2.set_xlabel("Year")
    ax2.legend(loc="lower right", fontsize=8.3, ncol=2)

    _header(
        fig,
        "Global Internet Adoption Rose Nearly 9x Since 2000 — Median Outpaces the Mean",
        "Unweighted global trajectory, P10–P90 spread, balanced-panel bias check, and annual country coverage (2000–2024)",
    )
    fig.savefig(FIG_DIR / "01_global_trajectory_and_divide.png", dpi=300)
    plt.close(fig)


def chart_02_regional(summary: dict) -> None:
    fig, ax = plt.subplots(figsize=(12, 7.0))
    fig.subplots_adjust(left=0.075, right=0.74, top=0.84, bottom=0.11)

    end_items = []
    for reg in WB_REGIONS:
        s = pd.DataFrame(summary["regional_series"][reg])
        color = REGION_COLORS[reg]
        lw = 2.7 if reg == "Middle East & North Africa" else 2.2
        ax.plot(s["year"], s["mean"], color=color, lw=lw)
        ax.scatter(s["year"].iloc[-1], s["mean"].iloc[-1], color=color, s=34, zorder=5)
        end_items.append((f"{reg}  ({s['mean'].iloc[-1]:.1f}%)", float(s["mean"].iloc[-1]), color))

    for lbl, true_y, adj_y, color in _deoverlap_y(end_items, min_gap=4.6, ymin=15, ymax=98):
        ax.annotate(
            lbl,
            xy=(2024, true_y),
            xytext=(2024.55, adj_y),
            fontsize=8.9,
            fontweight="bold" if "Middle East" in lbl else "normal",
            color=color,
            va="center",
            arrowprops={"arrowstyle": "-", "color": color, "lw": 0.7, "alpha": 0.55} if abs(adj_y - true_y) > 0.8 else None,
        )

    ax.set_xlim(1999.7, 2024.3)
    ax.set_ylim(0, 102)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_ylabel("Unweighted Regional Mean (%)")
    ax.set_xlabel("Year")

    _header(
        fig,
        "Sharp Regional Divergence Persists: Europe & North America Above 90%, Africa Below 45%",
        "Annual unweighted mean internet adoption across the 7 official World Bank regions (2000–2024)",
    )
    fig.savefig(FIG_DIR / "02_regional_trajectories.png", dpi=300)
    plt.close(fig)


def chart_03_convergence(summary: dict) -> None:
    ga = pd.DataFrame(summary["global_annual"])
    beta = summary["beta_convergence"]["2000_2024"]
    pts = pd.DataFrame(beta["points"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.2))
    fig.subplots_adjust(left=0.065, right=0.96, top=0.82, bottom=0.14, wspace=0.26)

    # Left: Sigma convergence (P90-P10 & Gini)
    l1 = ax1.plot(ga["year"], ga["p90_p10_gap"], color=TEAL, lw=2.5, label="P90–P10 Gap (pp, left axis)")
    ax1.set_ylabel("P90–P10 Spread (percentage points)", color=TEAL)
    ax1.tick_params(axis="y", labelcolor=TEAL)
    ax1.set_ylim(20, 92)
    ax1.set_xlabel("Year")
    ax1.set_title("σ-Convergence: Dispersion & Gini", fontsize=11.5, fontweight="bold", pad=10, color=INK)

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["right"].set_visible(True)
    ax1b.spines["right"].set_color(VERM)
    l2 = ax1b.plot(ga["year"], ga["gini_all"], color=VERM, lw=2.2, ls="--", label="Gini Coefficient (right axis)")
    ax1b.set_ylabel("Cross-Country Gini Coefficient", color=VERM)
    ax1b.tick_params(axis="y", labelcolor=VERM)
    ax1b.set_ylim(0, 0.85)
    ax1b.grid(False)
    lines = l1 + l2
    ax1.legend(lines, [l.get_label() for l in lines], loc="lower left", fontsize=8.5)

    # Right: Beta convergence scatter
    for reg in WB_REGIONS:
        sub = pts[pts["region"] == reg]
        if not sub.empty:
            ax2.scatter(sub["baseline_pct"], sub["gain_pp"], s=34, alpha=0.82, color=REGION_COLORS[reg], label=reg, edgecolor="white", linewidth=0.35)

    xs = np.linspace(0, pts["baseline_pct"].max() * 1.02, 100)
    ax2.plot(xs, beta["slope"] * xs + beta["intercept"], color=INK, lw=1.9, ls="--")
    ax2.set_title("β-Convergence: 2000 Baseline vs 2000–2024 Gain", fontsize=11.5, fontweight="bold", pad=10, color=INK)
    ax2.set_xlabel("2000 Adoption Rate (%)")
    ax2.set_ylabel("2000 → 2024 Gain (percentage points)")
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter())

    stat_box = (
        f"OLS Slope = {beta['slope']:.2f}\n"
        f"R² = {beta['r_squared']:.3f}  |  n = {beta['n_countries']}\n"
        f"p = {beta['p_value']:.2e}"
    )
    ax2.text(
        0.96, 0.96, stat_box, transform=ax2.transAxes, ha="right", va="top", fontsize=8.3,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": CARD, "edgecolor": "#CFC8BC"},
    )

    highlight_codes = {"SAU", "KWT", "EGY", "BDI", "USA", "KOR", "UZB", "BHR"}
    offsets = {
        "SAU": (8.0, 2.5),
        "KWT": (9.5, -2.5),
        "BHR": (-0.6, 4.0),
        "UZB": (6.0, -5.0),
        "EGY": (5.5, -2.5),
        "BDI": (3.0, 0.5),
        "USA": (-2.5, -4.0),
        "KOR": (-0.5, 4.0),
    }
    for _, r in pts[pts["country_code"].isin(highlight_codes)].iterrows():
        dx, dy = offsets.get(r["country_code"], (1.1, 1.3))
        ha = "right" if dx < 0 else "left"
        ax2.annotate(
            r["country_short"],
            (r["baseline_pct"], r["gain_pp"]),
            xytext=(r["baseline_pct"] + dx, r["gain_pp"] + dy),
            fontsize=7.6,
            color=INK,
            ha=ha,
            arrowprops={"arrowstyle": "-", "color": "#888", "lw": 0.5, "alpha": 0.5},
        )

    ax2.legend(loc="upper center", bbox_to_anchor=(0.48, -0.14), ncol=3, fontsize=7.2)
    fig.subplots_adjust(left=0.065, right=0.96, top=0.82, bottom=0.22, wspace=0.26)

    _header(
        fig,
        "Relative Inequality Fell Sharply, Yet Absolute Gaps Peaked Before Narrowing",
        "Testing σ-convergence (spread & Gini across 2000–2024) and β-convergence (catch-up growth vs 2000 baseline)",
    )
    fig.savefig(FIG_DIR / "03_sigma_beta_convergence.png", dpi=300)
    plt.close(fig)


def chart_04_movers_laggards(summary: dict) -> None:
    top12 = pd.DataFrame(summary["top_12_gainers"]).sort_values("total_gain_pp", ascending=True)
    bot12 = pd.DataFrame(summary["bottom_10_latest"]).sort_values("latest_pct", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.4))
    fig.subplots_adjust(left=0.11, right=0.96, top=0.82, bottom=0.12, wspace=0.36)

    # Left: Dumbbell Top 12 gainers
    y_pos = np.arange(len(top12))
    for i, (_, r) in enumerate(top12.iterrows()):
        ax1.plot([r["baseline_2000_pct"], r["latest_pct"]], [i, i], color="#B7C4CA", lw=2.6, zorder=1)
        ax1.scatter(r["baseline_2000_pct"], i, color=OCHRE, s=55, zorder=3, label="2000" if i == 0 else "")
        ax1.scatter(r["latest_pct"], i, color=TEAL, s=62, zorder=4, label="Latest (2024)" if i == 0 else "")
        ax1.text(r["latest_pct"] + 1.4, i, f"+{r['total_gain_pp']:.1f} pp", va="center", fontsize=8.0, color=INK, fontweight="bold")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(top12["country_short"], fontsize=9.0)
    ax1.set_xlim(-2, 117)
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_title("Top 12 Fastest 25-Year Climbers (2000 → 2024)", fontsize=11.0, fontweight="bold", pad=10)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.48, -0.10), ncol=2, fontsize=8.8)
    fig.subplots_adjust(left=0.11, right=0.96, top=0.82, bottom=0.16, wspace=0.36)
    ax1.grid(axis="y", visible=False)

    # Right: Bottom 10 latest
    yb = np.arange(len(bot12))
    colors = [REGION_COLORS[r] for r in bot12["region"]]
    ax2.barh(yb, bot12["latest_pct"], color=colors, height=0.66)
    for i, (_, r) in enumerate(bot12.iterrows()):
        ax2.text(r["latest_pct"] + 0.5, i, f"{r['latest_pct']:.1f}% ({int(r['latest_year'])})", va="center", fontsize=8.0, color=INK)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(bot12["country_short"], fontsize=9.0)
    ax2.set_xlim(0, 29)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_title("Bottom 10 Economies (Latest Reported Year)", fontsize=11.0, fontweight="bold", pad=10)
    ax2.grid(axis="y", visible=False)

    _header(
        fig,
        "GCC & Eurasia Led the Greatest Digital Leap; Fragile States Remain Below 20%",
        "Comparing the fastest 25-year improvers (left) against the 10 lowest-adoption economies globally (right)",
    )
    fig.savefig(FIG_DIR / "04_top_movers_and_laggards.png", dpi=300)
    plt.close(fig)


def chart_05_clusters(summary: dict) -> None:
    ci = summary["cluster_info"]
    profiles = ci["profiles"]
    curves = ci["curves"]
    cluster_colors = {
        "Digital Pioneers": TEAL,
        "Rapid Leapfroggers": SAGE,
        "Steady Convergers": OCHRE,
        "Persistently Underserved": VERM,
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.2), gridspec_kw={"width_ratios": [1.3, 1]})
    fig.subplots_adjust(left=0.065, right=0.96, top=0.82, bottom=0.21, wspace=0.30)

    for prof in profiles:
        lbl = prof["archetype"]
        c_df = pd.DataFrame(curves[lbl])
        col = cluster_colors[lbl]
        ax1.fill_between(c_df["year"], c_df["p25"], c_df["p75"], color=col, alpha=0.14)
        ax1.plot(c_df["year"], c_df["mean"], color=col, lw=2.4, label=f"{lbl} (n={prof['n_countries']})")

    ax1.set_ylim(0, 102)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Mean Adoption (%) ± IQR")
    ax1.set_title(f"4 Trajectory Archetypes (Silhouette = {ci['silhouette_scores']['4']:.3f})", fontsize=11.0, fontweight="bold", pad=10)
    ax1.legend(loc="upper left", fontsize=8.4)

    # Right: 100% stacked horizontal bar of regional composition
    labels = [p["archetype"] for p in profiles][::-1]
    lefts = np.zeros(len(labels))
    y = np.arange(len(labels))
    for reg in WB_REGIONS:
        pcts = []
        for lbl in labels:
            prof = next(p for p in profiles if p["archetype"] == lbl)
            cnt = prof["regional_counts"].get(reg, 0)
            pcts.append(cnt / prof["n_countries"] * 100.0)
        vals = np.array(pcts)
        ax2.barh(y, vals, left=lefts, color=REGION_COLORS[reg], height=0.62, label=reg)
        lefts += vals

    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=8.8)
    ax2.set_xlim(0, 100)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_title("Regional Composition of Each Archetype", fontsize=11.0, fontweight="bold", pad=10)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.48, -0.13), ncol=2, fontsize=7.6)
    ax2.grid(axis="y", visible=False)

    _header(
        fig,
        "K-Means Clustering Uncovers Four Distinct Digital Transformation Pathways",
        f"Grouped {ci['n_clustered']} economies with early/mid/recent history into 4 archetypes; {ci['n_insufficient_history']} excluded for short history",
    )
    fig.savefig(FIG_DIR / "05_trajectory_clusters.png", dpi=300)
    plt.close(fig)


def chart_06_mena(summary: dict) -> None:
    cs = pd.DataFrame(summary["countries"])
    arab = cs[cs["is_arab_world"] == 1].sort_values("latest_pct", ascending=True)
    sub_colors = {
        "GCC": TEAL,
        "North Africa & Levant": OCHRE,
        "Conflict-Affected": VERM,
    }
    glob_med = summary["kpis"]["median_2024_pct"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.8), gridspec_kw={"width_ratios": [1.1, 1.15]})
    fig.subplots_adjust(left=0.10, right=0.95, top=0.83, bottom=0.12, wspace=0.25)

    y = np.arange(len(arab))
    colors = [sub_colors[s] for s in arab["arab_subregion"]]
    ax1.barh(y, arab["latest_pct"], color=colors, height=0.68)
    ax1.axvline(glob_med, color=INK, ls="--", lw=1.3, label=f"Global Median ({glob_med:.1f}%)")
    for i, (_, r) in enumerate(arab.iterrows()):
        suffix = f" ({int(r['latest_year'])})" if r["latest_year"] < 2024 else ""
        ax1.text(r["latest_pct"] + 1.0, i, f"{r['latest_pct']:.1f}%{suffix}", va="center", fontsize=7.2, color=INK)
    ax1.set_yticks(y)
    lbls = [
        f"★ {r['country_short']}" if r["country_code"] == "EGY" else r["country_short"]
        for _, r in arab.iterrows()
    ]
    ax1.set_yticklabels(lbls, fontsize=8.3)
    ax1.set_xlim(0, 118)
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_title("22 Arab League Economies (Latest Reported)", fontsize=11.0, fontweight="bold", pad=10)
    from matplotlib.patches import Patch
    handles = [Patch(color=c, label=k) for k, c in sub_colors.items()] + [
        plt.Line2D([0], [0], color=INK, ls="--", lw=1.3, label=f"Global Med ({glob_med:.1f}%)")
    ]
    ax1.legend(handles=handles, loc="lower right", fontsize=7.6)
    ax1.grid(axis="y", visible=False)

    # Right: Selected trajectories
    spot_codes = [
        ("ARE", "UAE", TEAL, "-"),
        ("SAU", "Saudi Arabia", "#2B6CB0", "-"),
        ("EGY", "Egypt", VERM, "-"),
        ("MAR", "Morocco", OCHRE, "-"),
        ("JOR", "Jordan", SAGE, "-"),
        ("YEM", "Yemen", "#7C5295", "--"),
    ]
    end_pts = []
    for code, label, col, ls in spot_codes:
        s = summary["country_series"][code]
        ax2.plot(s["years"], s["values"], color=col, lw=2.5 if code == "EGY" else 2.0, ls=ls)
        end_pts.append((f"{label} ({s['values'][-1]:.1f}%)", float(s["values"][-1]), col))

    for lbl, true_y, adj_y, col in _deoverlap_y(end_pts, min_gap=5.2, ymin=10, ymax=100):
        x_end = summary["country_series"]["YEM"]["years"][-1] if lbl.startswith("Yemen") else 2024
        ax2.annotate(
            lbl,
            xy=(x_end, true_y),
            xytext=(x_end + 0.5, adj_y),
            fontsize=8.2,
            color=col,
            fontweight="bold" if lbl.startswith("Egypt") else "normal",
            va="center",
        )
    ax2.set_xlim(1999.7, 2030.2)
    ax2.set_ylim(0, 105)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_xlabel("Year")
    ax2.set_ylabel("Internet Users (%)")
    ax2.set_title("Historical Trajectories of Key Arab Economies", fontsize=11.0, fontweight="bold", pad=10)

    _header(
        fig,
        "A Three-Speed Arab World: Near-Universal GCC, Surging Egypt & Morocco, Fragile States Lagging",
        "All 22 Arab League economies compared against the global median, highlighting Egypt's rapid 2018–2024 climb",
    )
    fig.savefig(FIG_DIR / "06_mena_arab_world_spotlight.png", dpi=300)
    plt.close(fig)


def chart_07_anomalies_coverage(summary: dict) -> None:
    anom = pd.read_csv(PROCESSED_DIR / "anomalies_drops.csv")
    cs = pd.DataFrame(summary["countries"])

    top_drops = anom.sort_values("yoy_change_pp").head(6)
    top_jumps = anom.sort_values("yoy_change_pp", ascending=False).head(6)
    combo = pd.concat([top_drops, top_jumps], ignore_index=True).sort_values("yoy_change_pp")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.2))
    fig.subplots_adjust(left=0.13, right=0.96, top=0.82, bottom=0.14, wspace=0.52)

    y = np.arange(len(combo))
    bar_cols = [VERM if v < 0 else TEAL for v in combo["yoy_change_pp"]]
    ax1.barh(y, combo["yoy_change_pp"], color=bar_cols, height=0.66)
    ax1.axvline(0, color=INK, lw=0.9)
    for i, (_, r) in enumerate(combo.iterrows()):
        val = r["yoy_change_pp"]
        offset = -0.8 if val < 0 else 0.8
        ha = "right" if val < 0 else "left"
        ax1.text(val + offset, i, f"{val:+.1f} pp", va="center", ha=ha, fontsize=7.8, color=INK)
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{r['country_short']} ({int(r['year'])})" for _, r in combo.iterrows()], fontsize=8.3)
    ax1.set_xlim(-35, 56)
    ax1.set_xlabel("Consecutive-Year YoY Change (pp)")
    ax1.set_title("Largest YoY Drops & Structural Jumps", fontsize=11.0, fontweight="bold", pad=10)
    ax1.grid(axis="y", visible=False)

    # Right: Average data completeness % by region + stale counts
    reg_comp = (
        cs.groupby("region")
        .agg(mean_comp=("completeness_pct", "mean"), stale_n=("is_stale", "sum"), total_n=("country_code", "count"))
        .reindex(WB_REGIONS)
    )
    yr_pos = np.arange(len(reg_comp))
    ax2.barh(yr_pos, reg_comp["mean_comp"], color=[REGION_COLORS[r] for r in reg_comp.index], height=0.60)
    for i, (reg, r) in enumerate(reg_comp.iterrows()):
        ax2.text(r["mean_comp"] + 0.8, i, f"{r['mean_comp']:.1f}%  ({int(r['stale_n'])}/{int(r['total_n'])} stale)", va="center", fontsize=7.8, color=INK)
    ax2.set_yticks(yr_pos)
    ax2.set_yticklabels(reg_comp.index, fontsize=8.5)
    ax2.set_xlim(0, 122)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_xlabel("Average Reporting Completeness (25-Year Window)")
    ax2.set_title("Data Completeness & Stale Economies (<2024)", fontsize=11.0, fontweight="bold", pad=10)
    ax2.grid(axis="y", visible=False)

    _header(
        fig,
        "Data Quality Audit: 93.1% Overall Completeness with 29 Stale Economies & 62 YoY Shocks",
        "Extreme consecutive-year movements (often survey methodology shifts or conflict shocks) and regional reporting gaps",
    )
    fig.savefig(FIG_DIR / "07_anomalies_and_data_coverage.png", dpi=300)
    plt.close(fig)


def chart_08_forecasts(summary: dict) -> None:
    bt = summary["backtest"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.4), gridspec_kw={"width_ratios": [1.6, 0.9]})
    fig.subplots_adjust(left=0.065, right=0.95, top=0.82, bottom=0.13, wspace=0.26)

    end_items = []
    for reg in WB_REGIONS:
        act = pd.DataFrame(summary["regional_series"][reg])
        fc = pd.DataFrame(summary["aggregate_forecasts"][reg])
        col = REGION_COLORS[reg]
        ax1.plot(act["year"], act["mean"], color=col, lw=2.0)
        # Connect last actual to forecast smoothly
        fc_x = np.concatenate([[act["year"].iloc[-1]], fc["year"].to_numpy()])
        fc_y = np.concatenate([[act["mean"].iloc[-1]], fc["forecast_pct"].to_numpy()])
        ax1.plot(fc_x, fc_y, color=col, lw=2.0, ls="--")
        ax1.fill_between(fc["year"], fc["lower_90_pct"], fc["upper_90_pct"], color=col, alpha=0.09)
        end_items.append((f"{reg.replace(' & ', '/').replace('Middle East/North Africa', 'MENA').replace('Latin America/Caribbean', 'LAC').replace('Europe/Central Asia', 'ECA').replace('East Asia/Pacific', 'EAP').replace('Sub-Saharan Africa', 'SSA')} ({fc['forecast_pct'].iloc[-1]:.1f}%)", float(fc["forecast_pct"].iloc[-1]), col))

    ax1.axvline(2024, color=INK, ls=":", lw=1.2)
    ax1.text(2024.15, 10, "Forecast →", fontsize=8.0, color=MUTED)
    for lbl, true_y, adj_y, col in _deoverlap_y(end_items, min_gap=4.9, ymin=18, ymax=100):
        ax1.annotate(lbl, xy=(2030, true_y), xytext=(2030.35, adj_y), fontsize=8.0, color=col, va="center")

    ax1.set_xlim(1999.7, 2035.8)
    ax1.set_ylim(0, 105)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Unweighted Regional Mean (%)")
    ax1.set_title("Regional Actuals (2000–2024) + Logistic Forecast (2025–2030)", fontsize=10.8, fontweight="bold", pad=10)

    # Right: Holdout Backtest comparison
    metrics = ["MAE\n(pp)", "RMSE\n(pp)", "Predictions\n>100% (%)"]
    log_vals = [bt["logistic"]["mae"], bt["logistic"]["rmse"], bt["logistic"]["pct_above_100"]]
    lin_vals = [bt["linear_ols_10yr"]["mae"], bt["linear_ols_10yr"]["rmse"], bt["linear_ols_10yr"]["pct_above_100"]]
    x = np.arange(len(metrics))
    w = 0.34
    b1 = ax2.bar(x - w / 2, log_vals, w, color=TEAL, label="Logistic S-Curve")
    b2 = ax2.bar(x + w / 2, lin_vals, w, color=OCHRE, label="Linear OLS (10-yr)")
    for bars in [b1, b2]:
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.35, f"{h:.2f}", ha="center", va="bottom", fontsize=7.9, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=8.8)
    ax2.set_ylim(0, 16)
    ax2.set_ylabel("Error / Invalid Rate")
    ax2.set_title(f"2020–2024 Holdout Backtest (n={bt['n_economies_tested']})", fontsize=10.8, fontweight="bold", pad=10)
    ax2.legend(loc="upper left", fontsize=8.3)
    ax2.grid(axis="x", visible=False)

    _header(
        fig,
        f"Logistic S-Curve Projects Global Mean Reaching {summary['kpis']['forecast_2030_global_mean']:.1f}% by 2030 — Outperforming Linear OLS",
        "Bounded S-curve forecasts (with 90% residual bands) vs 10-year linear extrapolation on 2020–2024 holdout test",
    )
    fig.savefig(FIG_DIR / "08_logistic_forecasts_2030.png", dpi=300)
    plt.close(fig)


def generate_all_charts() -> list[Path]:
    _apply_style()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    summary = json.loads((PROCESSED_DIR / "analytics_summary.json").read_text(encoding="utf-8"))
    chart_01_global(summary)
    chart_02_regional(summary)
    chart_03_convergence(summary)
    chart_04_movers_laggards(summary)
    chart_05_clusters(summary)
    chart_06_mena(summary)
    chart_07_anomalies_coverage(summary)
    chart_08_forecasts(summary)
    files = sorted(FIG_DIR.glob("*.png"))
    print(f"[CHARTS] Generated {len(files)} PNG charts in {FIG_DIR}")
    return files


if __name__ == "__main__":
    generate_all_charts()
