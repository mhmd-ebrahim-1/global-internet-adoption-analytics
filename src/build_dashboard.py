"""Build standalone bilingual (EN/AR RTL) Editorial Executive HTML Dashboard."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "outputs" / "dashboard"
DASH_PATH = DASH_DIR / "index.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Global Internet Adoption Analytics (2000–2024 & 2030 Forecast)</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Fraunces:opsz,wght@9..144,600;9..144,700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js" defer></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js" defer></script>
<style>
  :root {
    --paper: #FAF8F4;
    --card: #FFFFFF;
    --card-alt: #F3EFE8;
    --ink: #14191F;
    --muted: #5A6572;
    --line: #E2DDD3;
    --teal: #0F5C6E;
    --teal-soft: #E6F1F3;
    --vermilion: #C84B31;
    --sage: #2E7D6B;
    --ochre: #D98A2B;
    --blue: #2B6CB0;
    --purple: #7C5295;
    --brown: #8B5E3C;
    --font-display: 'Fraunces', Georgia, serif;
    --font-body: 'Plus Jakarta Sans', system-ui, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, monospace;
    --shadow: 0 2px 10px rgba(20, 25, 31, 0.04);
  }
  html[dir="rtl"] {
    --font-display: 'Amiri', Georgia, serif;
    --font-body: 'IBM Plex Sans Arabic', system-ui, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--font-body);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }
  .shell {
    max-width: 1380px;
    margin: 0 auto;
    padding: 20px 24px 64px;
  }
  /* Masthead */
  .masthead {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 16px;
    padding-bottom: 18px;
    border-bottom: 2px solid var(--ink);
    margin-bottom: 22px;
  }
  .eyebrow {
    font-family: var(--font-mono);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--vermilion);
    margin-bottom: 6px;
    font-weight: 600;
  }
  h1.title {
    margin: 0;
    font-family: var(--font-display);
    font-size: clamp(1.9rem, 3.2vw, 2.75rem);
    line-height: 1.1;
    color: var(--ink);
    letter-spacing: -0.02em;
  }
  .subtitle {
    margin: 8px 0 0;
    color: var(--muted);
    font-size: 0.94rem;
    max-width: 720px;
  }
  .masthead-controls {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .lang-toggle {
    display: inline-flex;
    border: 1px solid var(--ink);
    border-radius: 6px;
    overflow: hidden;
    background: var(--card);
  }
  .lang-toggle button {
    border: 0;
    background: transparent;
    padding: 7px 14px;
    font-family: var(--font-body);
    font-size: 13px;
    font-weight: 600;
    color: var(--ink);
    cursor: pointer;
    transition: background .15s, color .15s;
  }
  .lang-toggle button.active {
    background: var(--ink);
    color: var(--paper);
  }
  .note-pill {
    font-family: var(--font-mono);
    font-size: 11px;
    background: var(--teal-soft);
    color: var(--teal);
    padding: 6px 10px;
    border-radius: 4px;
    border: 1px solid #C5DCE1;
  }
  /* KPI Ribbon */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 24px;
  }
  @media (max-width: 1100px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
  @media (max-width: 640px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--line);
    border-top: 3px solid var(--teal);
    border-radius: 6px;
    padding: 14px 16px;
    box-shadow: var(--shadow);
  }
  .kpi-card.accent { border-top-color: var(--vermilion); }
  .kpi-card.sage { border-top-color: var(--sage); }
  .kpi-card.ochre { border-top-color: var(--ochre); }
  .kpi-label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    font-weight: 600;
    margin-bottom: 6px;
  }
  .kpi-val {
    font-family: var(--font-mono);
    font-size: 1.55rem;
    font-weight: 600;
    color: var(--ink);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
  }
  .kpi-sub {
    margin-top: 5px;
    font-size: 11.5px;
    color: var(--muted);
  }
  /* Cards & Sections */
  .panel {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 20px 22px;
    margin-bottom: 22px;
    box-shadow: var(--shadow);
  }
  .panel-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 14px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--line);
  }
  .panel-title {
    margin: 0;
    font-family: var(--font-display);
    font-size: 1.32rem;
    color: var(--ink);
  }
  .panel-desc {
    margin: 3px 0 0;
    font-size: 12.5px;
    color: var(--muted);
  }
  .grid-2 {
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 18px;
    margin-bottom: 22px;
  }
  .grid-2-eq {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    margin-bottom: 22px;
  }
  @media (max-width: 980px) {
    .grid-2, .grid-2-eq { grid-template-columns: 1fr; }
  }
  .grid-2 .panel, .grid-2-eq .panel { margin-bottom: 0; }
  /* Controls */
  .controls {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .btn, select, input[type="text"] {
    font-family: var(--font-body);
    font-size: 12.5px;
    padding: 6px 11px;
    border-radius: 5px;
    border: 1px solid var(--line);
    background: var(--card-alt);
    color: var(--ink);
  }
  .btn {
    cursor: pointer;
    font-weight: 600;
    transition: background .15s;
  }
  .btn:hover { background: #E7E1D6; }
  .btn.primary { background: var(--teal); color: #fff; border-color: var(--teal); }
  .btn.primary:hover { background: #0B4654; }
  .btn.active-tab { background: var(--ink); color: #fff; border-color: var(--ink); }
  .scrubber {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-top: 10px;
    padding: 10px 14px;
    background: var(--card-alt);
    border-radius: 6px;
  }
  .scrubber input[type="range"] {
    flex: 1;
    accent-color: var(--teal);
  }
  .year-badge {
    font-family: var(--font-mono);
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--teal);
    min-width: 56px;
    text-align: center;
  }
  #world-map { width: 100%; height: 420px; }
  .chart-wrap { position: relative; height: 320px; width: 100%; }
  .chart-wrap.tall { height: 370px; }
  .stat-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
  }
  .badge {
    font-family: var(--font-mono);
    font-size: 11px;
    padding: 4px 9px;
    border-radius: 4px;
    background: var(--card-alt);
    border: 1px solid var(--line);
    color: var(--ink);
  }
  .badge.sig { background: #E6F1F3; color: var(--teal); border-color: #B8D5DC; }
  .badge.warn { background: #FBF0EC; color: var(--vermilion); border-color: #ECC5B9; }
  /* Comparator chips */
  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 10px;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    background: var(--card-alt);
    border: 1px solid var(--line);
  }
  .chip button {
    border: 0;
    background: none;
    cursor: pointer;
    font-size: 14px;
    color: var(--muted);
    padding: 0;
    line-height: 1;
  }
  .chip-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    display: inline-block;
  }
  /* Table */
  .table-scroll {
    max-height: 440px;
    overflow: auto;
    border: 1px solid var(--line);
    border-radius: 6px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
  }
  thead th {
    position: sticky;
    top: 0;
    background: var(--ink);
    color: var(--paper);
    padding: 9px 10px;
    text-align: left;
    font-weight: 600;
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
  }
  html[dir="rtl"] thead th, html[dir="rtl"] tbody td { text-align: right; }
  tbody td {
    padding: 8px 10px;
    border-bottom: 1px solid var(--line);
    font-variant-numeric: tabular-nums;
  }
  tbody tr:nth-child(even) { background: #FAF8F4; }
  tbody tr:hover { background: var(--teal-soft); }
  .num { font-family: var(--font-mono); text-align: right !important; }
  .tier-tag {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 3px;
    font-size: 10.5px;
    font-weight: 600;
    white-space: nowrap;
  }
  .tier-mature { background: #E6F1F3; color: #0F5C6E; }
  .tier-advancing { background: #E8F3EE; color: #2E7D6B; }
  .tier-emerging { background: #FCF4E6; color: #9E6216; }
  .tier-nascent { background: #FBECE8; color: #B43E26; }
  .footer-bar {
    margin-top: 32px;
    padding-top: 14px;
    border-top: 1px solid var(--line);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    font-size: 12px;
    color: var(--muted);
    gap: 8px;
  }
  .offline-msg {
    padding: 24px;
    text-align: center;
    background: var(--card-alt);
    border-radius: 6px;
    color: var(--muted);
    font-size: 13px;
  }
</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div>
      <div class="eyebrow" data-i18n="eyebrow">World Bank WDI · IT.NET.USER.ZS · 2000–2024 & 2030 Forecast</div>
      <h1 class="title" data-i18n="title">Global Internet Adoption Analytics</h1>
      <p class="subtitle" data-i18n="subtitle">End-to-end empirical analysis of 210 economies across 25 years, featuring statistical convergence tests, K-Means trajectory archetypes, and bounded logistic S-curve projections to 2030.</p>
    </div>
    <div class="masthead-controls">
      <span class="note-pill" data-i18n="unweighted_pill">Unweighted Economy Metrics</span>
      <div class="lang-toggle" role="group" aria-label="Language toggle">
        <button id="btn-en" class="active" type="button">EN</button>
        <button id="btn-ar" type="button">عربي</button>
      </div>
    </div>
  </header>

  <section class="kpi-grid" id="kpi-grid"></section>

  <!-- World Choropleth Map + Timeline Scrubber -->
  <section class="panel">
    <div class="panel-head">
      <div>
        <h2 class="panel-title" data-i18n="map_title">Interactive World Atlas (2000–2024)</h2>
        <p class="panel-desc" data-i18n="map_desc">Scrub or animate through 25 years of global connectivity. Filter by World Bank region to focus.</p>
      </div>
      <div class="controls">
        <select id="map-region-filter" aria-label="Filter map by region">
          <option value="ALL">All Regions (210)</option>
        </select>
      </div>
    </div>
    <div id="world-map"></div>
    <div class="scrubber">
      <button id="play-btn" class="btn primary" type="button" data-i18n="play">▶ Play</button>
      <input id="year-slider" type="range" min="2000" max="2024" value="2024" step="1" aria-label="Select year" />
      <span class="year-badge" id="year-display">2024</span>
    </div>
  </section>

  <!-- Regional Trajectories & Beta Convergence -->
  <div class="grid-2">
    <section class="panel">
      <div class="panel-head">
        <div>
          <h2 class="panel-title" data-i18n="reg_title">Regional Trajectories (2000–2024)</h2>
          <p class="panel-desc" data-i18n="reg_desc">Compare all-reported vs balanced panel (n=173) and mean vs median.</p>
        </div>
        <div class="controls">
          <button id="btn-mode-mean" class="btn active-tab" type="button" data-i18n="mean">Mean</button>
          <button id="btn-mode-median" class="btn" type="button" data-i18n="median">Median</button>
          <button id="btn-mode-bal" class="btn" type="button" data-i18n="balanced">Balanced</button>
        </div>
      </div>
      <div class="chart-wrap"><canvas id="chart-regions"></canvas></div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2 class="panel-title" data-i18n="beta_title">β-Convergence: 2000 Baseline vs 25-Yr Gain</h2>
          <p class="panel-desc" data-i18n="beta_desc">Negative slope confirms catch-up growth among initially underserved economies.</p>
        </div>
      </div>
      <div class="chart-wrap"><canvas id="chart-beta"></canvas></div>
      <div class="stat-badges" id="beta-badges"></div>
    </section>
  </div>

  <!-- Multi-Country Comparator & 2030 Forecast -->
  <section class="panel">
    <div class="panel-head">
      <div>
        <h2 class="panel-title" data-i18n="comp_title">Multi-Economy Trajectory & 2030 Logistic Forecast Comparator</h2>
        <p class="panel-desc" data-i18n="comp_desc">Solid lines = actuals (2000–2024). Dashed lines = bounded logistic S-curve projections (2025–2030).</p>
      </div>
      <div class="controls">
        <select id="comp-add-select" aria-label="Add economy to comparison"></select>
        <button id="comp-add-btn" class="btn primary" type="button" data-i18n="add_economy">+ Add (max 6)</button>
      </div>
    </div>
    <div class="chip-row" id="comp-chips"></div>
    <div class="chart-wrap tall"><canvas id="chart-comparator"></canvas></div>
    <div class="stat-badges" id="forecast-badges"></div>
  </section>

  <!-- Digital Archetypes & MENA Spotlight -->
  <div class="grid-2-eq">
    <section class="panel">
      <div class="panel-head">
        <div>
          <h2 class="panel-title" data-i18n="arch_title">K-Means Digital Archetypes (k=4)</h2>
          <p class="panel-desc" data-i18n="arch_desc">Mean adoption curves for four distinct transformation pathways.</p>
        </div>
      </div>
      <div class="chart-wrap"><canvas id="chart-archetypes"></canvas></div>
      <div class="stat-badges" id="cluster-badges"></div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2 class="panel-title" data-i18n="mena_title">Arab World Spotlight (22 Economies)</h2>
          <p class="panel-desc" data-i18n="mena_desc">Latest adoption vs global unweighted median by subregion.</p>
        </div>
      </div>
      <div class="chart-wrap"><canvas id="chart-mena"></canvas></div>
    </section>
  </div>

  <!-- Searchable Country Explorer -->
  <section class="panel">
    <div class="panel-head">
      <div>
        <h2 class="panel-title" data-i18n="exp_title">Economy Explorer & Export</h2>
        <p class="panel-desc" data-i18n="exp_desc">Search, filter, sort all 210 economies and export filtered records as CSV.</p>
      </div>
      <div class="controls">
        <input id="search-input" type="text" placeholder="Search economy..." />
        <select id="filter-region"><option value="ALL">All Regions</option></select>
        <select id="filter-tier"><option value="ALL">All Tiers</option></select>
        <select id="filter-arch"><option value="ALL">All Archetypes</option></select>
        <button id="export-csv-btn" class="btn primary" type="button" data-i18n="export_csv">Export CSV</button>
      </div>
    </div>
    <div class="table-scroll">
      <table id="explorer-table">
        <thead>
          <tr>
            <th data-col="country_short" data-i18n="col_econ">Economy</th>
            <th data-col="region" data-i18n="col_reg">Region</th>
            <th data-col="latest_year" data-i18n="col_yr">Year</th>
            <th data-col="baseline_2000_pct" data-i18n="col_2000">2000 %</th>
            <th data-col="latest_pct" data-i18n="col_latest">Latest %</th>
            <th data-col="total_gain_pp" data-i18n="col_gain">Gain (pp)</th>
            <th data-col="forecast_2030_pct" data-i18n="col_2030">2030 Fcst %</th>
            <th data-col="archetype" data-i18n="col_arch">Archetype</th>
            <th data-col="adoption_tier_latest" data-i18n="col_tier">Tier</th>
            <th data-col="completeness_pct" data-i18n="col_comp">Comp. %</th>
          </tr>
        </thead>
        <tbody id="explorer-tbody"></tbody>
      </table>
    </div>
  </section>

  <footer class="footer-bar">
    <span data-i18n="footer_src">Source: World Bank World Development Indicators (IT.NET.USER.ZS), 2000–2024.</span>
    <span data-i18n="footer_note">Note: No population column exists in source CSV — all cross-country averages/medians are unweighted.</span>
  </footer>
</div>

<script id="dashboard-data" type="application/json">__EMBEDDED_DATA__</script>
<script>
(function() {
  const DATA = JSON.parse(document.getElementById('dashboard-data').textContent);
  const REGION_COLORS = {
    "North America": "#0F5C6E",
    "Europe & Central Asia": "#2B6CB0",
    "Middle East & North Africa": "#C84B31",
    "Latin America & Caribbean": "#D98A2B",
    "East Asia & Pacific": "#2E7D6B",
    "South Asia": "#7C5295",
    "Sub-Saharan Africa": "#8B5E3C"
  };
  const COMP_PALETTE = ["#C84B31", "#0F5C6E", "#2E7D6B", "#D98A2B", "#2B6CB0", "#7C5295"];
  const ARCH_COLORS = {
    "Digital Pioneers": "#0F5C6E",
    "Rapid Leapfroggers": "#2E7D6B",
    "Steady Convergers": "#D98A2B",
    "Persistently Underserved": "#C84B31"
  };
  const I18N = {
    en: {
      eyebrow: "World Bank WDI · IT.NET.USER.ZS · 2000–2024 & 2030 Forecast",
      title: "Global Internet Adoption Analytics",
      subtitle: "End-to-end empirical analysis of 210 economies across 25 years, featuring statistical convergence tests, K-Means trajectory archetypes, and bounded logistic S-curve projections to 2030.",
      unweighted_pill: "Unweighted Economy Metrics",
      map_title: "Interactive World Atlas (2000–2024)",
      map_desc: "Scrub or animate through 25 years of global connectivity. Filter by World Bank region to focus.",
      play: "▶ Play", pause: "❚❚ Pause",
      reg_title: "Regional Trajectories (2000–2024)",
      reg_desc: "Compare all-reported vs balanced panel (n=173) and mean vs median.",
      mean: "Mean", median: "Median", balanced: "Balanced",
      beta_title: "β-Convergence: 2000 Baseline vs 25-Yr Gain",
      beta_desc: "Negative slope confirms catch-up growth among initially underserved economies.",
      comp_title: "Multi-Economy Trajectory & 2030 Logistic Forecast Comparator",
      comp_desc: "Solid lines = actuals (2000–2024). Dashed lines = bounded logistic S-curve projections (2025–2030).",
      add_economy: "+ Add (max 6)",
      arch_title: "K-Means Digital Archetypes (k=4)",
      arch_desc: "Mean adoption curves for four distinct transformation pathways.",
      mena_title: "Arab World Spotlight (22 Economies)",
      mena_desc: "Latest adoption vs global unweighted median by subregion.",
      exp_title: "Economy Explorer & Export",
      exp_desc: "Search, filter, sort all 210 economies and export filtered records as CSV.",
      export_csv: "Export CSV",
      col_econ: "Economy", col_reg: "Region", col_yr: "Year", col_2000: "2000 %",
      col_latest: "Latest %", col_gain: "Gain (pp)", col_2030: "2030 Fcst %",
      col_arch: "Archetype", col_tier: "Tier", col_comp: "Comp. %",
      footer_src: "Source: World Bank World Development Indicators (IT.NET.USER.ZS), 2000–2024.",
      footer_note: "Note: No population column exists in source CSV — all cross-country averages/medians are unweighted.",
      kpis: [
        "Economies Analyzed", "2024 Mean / Median", "Median 25-Yr Gain",
        "COVID-19 Velocity", "P90–P10 Gap (2024)", "2030 Global Forecast"
      ]
    },
    ar: {
      eyebrow: "مؤشرات البنك الدولي · IT.NET.USER.ZS · 2000–2024 وتوقعات 2030",
      title: "تحليلات انتشار الإنترنت عالمياً",
      subtitle: "تحليل بيانات شامل من البداية للنهاية لـ 210 اقتصاد خلال 25 عاماً، يتضمن اختبارات التقارب الإحصائي، تصنيف المسارات الرقمية (K-Means)، والتنبؤ اللوجستي حتى 2030.",
      unweighted_pill: "متوسطات غير موزونة بالسكان",
      map_title: "أطلس العالم التفاعلي (2000–2024)",
      map_desc: "تحرك عبر الزمن أو شغّل العرض المتحرك لمتابعة تطور الاتصال العالمي وتصفية المناطق.",
      play: "▶ تشغيل", pause: "❚❚ إيقاف",
      reg_title: "مسارات المناطق الجغرافية (2000–2024)",
      reg_desc: "قارن بين كافة الدول والعينة المتوازنة (173 دولة)، والمتوسط مقابل الوسيط.",
      mean: "المتوسط", median: "الوسيط", balanced: "العينة المتوازنة",
      beta_title: "تقارب بيتا (β): خط أساس 2000 مقابل النمو",
      beta_desc: "الميل السالب يوضح تسارع نمو الدول التي بدأت من مستويات منخفضة.",
      comp_title: "مقارن الدول وتوقعات 2030 اللوجستية",
      comp_desc: "الخط المتصل = القيم الفعلية (2000–2024). الخط المتقطع = التوقعات اللوجستية (2025–2030).",
      add_economy: "+ إضافة (أقصى 6)",
      arch_title: "الأنماط الرقمية الأربعة (K-Means)",
      arch_desc: "متوسط منحنيات التبني لأربعة مسارات تحول رقمي متميزة.",
      mena_title: "تركيز على العالم العربي (22 دولة)",
      mena_desc: "أحدث نسبة استخدام للإنترنت مقارنة بالوسيط العالمي حسب الإقليم الفرعي.",
      exp_title: "مستكشف الدول والتصدير",
      exp_desc: "ابحث وصفّ ورتّب جميع الاقتصادات (210) مع إمكانية التصدير كملف CSV.",
      export_csv: "تصدير CSV",
      col_econ: "الدولة", col_reg: "المنطقة", col_yr: "السنة", col_2000: "2000 %",
      col_latest: "الأحدث %", col_gain: "النمو (نقطة)", col_2030: "توقع 2030 %",
      col_arch: "النمط الرقمي", col_tier: "الفئة", col_comp: "الاكتمال %",
      footer_src: "المصدر: مؤشرات التنمية العالمية للبنك الدولي (IT.NET.USER.ZS)، 2000–2024.",
      footer_note: "تنبيه منهجي: البيانات لا تتضمن عدد السكان، لذا فإن كافة المتوسطات والوسيطات غير موزونة.",
      kpis: [
        "عدد الاقتصادات", "متوسط / وسيط 2024", "وسيط النمو (25 عاماً)",
        "سرعة فترة كورونا", "فجوة P90–P10 (2024)", "توقع العالم 2030"
      ]
    }
  };

  let lang = 'en';
  let regMode = 'mean';
  let selectedComp = ['EGY', 'SAU', 'ARE', 'USA', 'IND', 'NGA'];
  let sortCol = 'latest_pct';
  let sortAsc = false;
  let animTimer = null;
  const charts = {};

  function renderKPIs() {
    const k = DATA.kpis;
    const m = DATA.metadata;
    const wx = DATA.hypothesis_tests.wilcoxon_covid_acceleration;
    const labels = I18N[lang].kpis;
    const cards = [
      { cls: '', label: labels[0], val: `${m.unique_economies}`, sub: `${m.balanced_panel_count} balanced · ${m.overall_completeness_pct}% complete` },
      { cls: 'sage', label: labels[1], val: `${k.mean_2024_pct.toFixed(1)}%`, sub: `Median: ${k.median_2024_pct.toFixed(1)}% (2000: ${k.mean_2000_pct.toFixed(1)}%)` },
      { cls: '', label: labels[2], val: `+${k.median_25yr_gain_pp.toFixed(1)} pp`, sub: `Mean gain: +${k.mean_25yr_gain_pp.toFixed(1)} pp` },
      { cls: 'ochre', label: labels[3], val: `${wx.covid_median_pp_yr >= 0 ? '+' : ''}${wx.covid_median_pp_yr.toFixed(2)}`, sub: `pp/yr · Wilcoxon p=${wx.p_value.toFixed(2)}` },
      { cls: 'accent', label: labels[4], val: `${k.p90_p10_gap_2024.toFixed(1)} pp`, sub: `Gini: ${k.gini_2000.toFixed(2)} → ${k.gini_2024.toFixed(2)}` },
      { cls: 'sage', label: labels[5], val: `${k.forecast_2030_global_mean.toFixed(1)}%`, sub: `Egypt 2030: ${k.forecast_2030_egypt.toFixed(1)}%` }
    ];
    document.getElementById('kpi-grid').innerHTML = cards.map(c =>
      `<div class="kpi-card ${c.cls}">
         <div class="kpi-label">${c.label}</div>
         <div class="kpi-val">${c.val}</div>
         <div class="kpi-sub">${c.sub}</div>
       </div>`
    ).join('');
  }

  function renderBadges() {
    const beta = DATA.beta_convergence['2000_2024'];
    const kw = DATA.hypothesis_tests.kruskal_wallis_regions.latest_all_economies;
    const bt = DATA.backtest;
    const ci = DATA.cluster_info;
    document.getElementById('beta-badges').innerHTML =
      `<span class="badge sig">Slope = ${beta.slope.toFixed(2)}</span>
       <span class="badge sig">R² = ${beta.r_squared.toFixed(3)}</span>
       <span class="badge">n = ${beta.n_countries}</span>
       <span class="badge sig">Kruskal-Wallis p = ${kw.p_value.toExponential(1)}</span>`;
    document.getElementById('forecast-badges').innerHTML =
      `<span class="badge sig">Backtest Logistic RMSE = ${bt.logistic.rmse.toFixed(2)}</span>
       <span class="badge warn">Linear OLS RMSE = ${bt.linear_ols_10yr.rmse.toFixed(2)} (${bt.linear_ols_10yr.pct_above_100}% >100%)</span>
       <span class="badge">Logistic fits: ${DATA.metadata.logistic_model_count} / ${DATA.metadata.unique_economies}</span>`;
    document.getElementById('cluster-badges').innerHTML =
      `<span class="badge sig">Silhouette (k=4) = ${ci.silhouette_scores['4']}</span>
       <span class="badge">Clustered: ${ci.n_clustered}</span>
       <span class="badge">Short history: ${ci.n_insufficient_history}</span>`;
  }

  function initDropdowns() {
    const regions = Object.keys(REGION_COLORS);
    const mapSel = document.getElementById('map-region-filter');
    const tblReg = document.getElementById('filter-region');
    regions.forEach(r => {
      mapSel.insertAdjacentHTML('beforeend', `<option value="${r}">${r}</option>`);
      tblReg.insertAdjacentHTML('beforeend', `<option value="${r}">${r}</option>`);
    });
    const tiers = ["Mature (>=80%)", "Advancing (50-80%)", "Emerging (20-50%)", "Nascent (<20%)"];
    tiers.forEach(t => document.getElementById('filter-tier').insertAdjacentHTML('beforeend', `<option value="${t}">${t}</option>`));
    const archs = ["Digital Pioneers", "Rapid Leapfroggers", "Steady Convergers", "Persistently Underserved", "Insufficient History"];
    archs.forEach(a => document.getElementById('filter-arch').insertAdjacentHTML('beforeend', `<option value="${a}">${a}</option>`));

    const compSel = document.getElementById('comp-add-select');
    [...DATA.countries].sort((a, b) => a.country_short.localeCompare(b.country_short)).forEach(c => {
      compSel.insertAdjacentHTML('beforeend', `<option value="${c.country_code}">${c.country_short} (${c.country_code})</option>`);
    });
  }

  function renderMap(year) {
    const el = document.getElementById('world-map');
    if (typeof Plotly === 'undefined') {
      el.innerHTML = `<div class="offline-msg">Interactive world map requires Plotly.js CDN (offline mode detected). All tables and local stats remain active.</div>`;
      return;
    }
    const regFilter = document.getElementById('map-region-filter').value;
    const byCode = Object.fromEntries(DATA.countries.map(c => [c.country_code, c]));
    const rows = (DATA.map_by_year[String(year)] || []).filter(([code]) => {
      return regFilter === 'ALL' || (byCode[code] && byCode[code].region === regFilter);
    });
    const locs = rows.map(r => r[0]);
    const vals = rows.map(r => r[1]);
    const texts = rows.map(([code, val]) => {
      const c = byCode[code];
      const gain = c && c.total_gain_pp != null ? `+${c.total_gain_pp.toFixed(1)} pp` : 'N/A';
      return `<b>${c ? c.country_short : code}</b><br>${year}: <b>${val.toFixed(1)}%</b><br>Region: ${c ? c.region : ''}<br>25-Yr Gain: ${gain}`;
    });
    const trace = {
      type: 'choropleth',
      locations: locs,
      z: vals,
      text: texts,
      hoverinfo: 'text',
      zmin: 0,
      zmax: 100,
      colorscale: [
        [0, '#F5EFE6'],
        [0.2, '#E8C59B'],
        [0.45, '#89B8B8'],
        [0.72, '#2B7A8B'],
        [1, '#0B3E4D']
      ],
      colorbar: { title: '% Users', thickness: 14, len: 0.78 },
      marker: { line: { color: '#FFFFFF', width: 0.5 } }
    };
    const layout = {
      margin: { t: 4, b: 4, l: 4, r: 4 },
      paper_bgcolor: '#FFFFFF',
      geo: {
        showframe: false,
        showcoastlines: true,
        coastlinecolor: '#CFC8BC',
        projection: { type: 'natural earth' },
        bgcolor: '#FFFFFF',
        landcolor: '#EAE5DC'
      }
    };
    Plotly.react(el, [trace], layout, { responsive: true, displayModeBar: false });
    document.getElementById('year-display').textContent = year;
  }

  function renderRegionalChart() {
    if (typeof Chart === 'undefined') return;
    if (charts.regions) charts.regions.destroy();
    const years = Array.from({ length: 25 }, (_, i) => 2000 + i);
    const key = regMode === 'median' ? 'median' : (regMode === 'balanced' ? 'balanced_mean' : 'mean');
    const datasets = Object.keys(REGION_COLORS).map(reg => {
      const ser = Object.fromEntries(DATA.regional_series[reg].map(d => [d.year, d[key]]));
      return {
        label: reg,
        data: years.map(y => ser[y] ?? null),
        borderColor: REGION_COLORS[reg],
        backgroundColor: REGION_COLORS[reg],
        borderWidth: reg === 'Middle East & North Africa' ? 3 : 2,
        pointRadius: 0,
        tension: 0.2
      };
    });
    charts.regions = new Chart(document.getElementById('chart-regions'), {
      type: 'line',
      data: { labels: years, datasets },
      options: {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } } },
        scales: { y: { min: 0, max: 100, ticks: { callback: v => v + '%' } } }
      }
    });
  }

  function renderBetaChart() {
    if (typeof Chart === 'undefined') return;
    if (charts.beta) charts.beta.destroy();
    const beta = DATA.beta_convergence['2000_2024'];
    const datasets = Object.keys(REGION_COLORS).map(reg => ({
      label: reg,
      data: beta.points.filter(p => p.region === reg).map(p => ({ x: p.baseline_pct, y: p.gain_pp, name: p.country_short })),
      backgroundColor: REGION_COLORS[reg],
      pointRadius: 4,
      pointHoverRadius: 6
    }));
    const maxX = Math.max(...beta.points.map(p => p.baseline_pct));
    datasets.push({
      label: 'OLS Trend',
      type: 'line',
      data: [{ x: 0, y: beta.intercept }, { x: maxX, y: beta.slope * maxX + beta.intercept }],
      borderColor: '#14191F',
      borderDash: [5, 5],
      borderWidth: 2,
      pointRadius: 0
    });
    charts.beta = new Chart(document.getElementById('chart-beta'), {
      type: 'scatter',
      data: { datasets },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => ctx.raw.name ? `${ctx.raw.name}: 2000=${ctx.raw.x}%, Gain=+${ctx.raw.y} pp` : `OLS: y=${ctx.raw.y.toFixed(1)}`
            }
          }
        },
        scales: {
          x: { title: { display: true, text: '2000 Baseline (%)' }, ticks: { callback: v => v + '%' } },
          y: { title: { display: true, text: '2000→2024 Gain (pp)' } }
        }
      }
    });
  }

  function renderComparator() {
    const byCode = Object.fromEntries(DATA.countries.map(c => [c.country_code, c]));
    document.getElementById('comp-chips').innerHTML = selectedComp.map((code, i) => {
      const col = COMP_PALETTE[i % COMP_PALETTE.length];
      return `<span class="chip"><span class="chip-dot" style="background:${col}"></span>${byCode[code].country_short}<button type="button" data-remove="${code}" aria-label="Remove">×</button></span>`;
    }).join('');
    document.querySelectorAll('[data-remove]').forEach(btn => {
      btn.onclick = () => {
        selectedComp = selectedComp.filter(c => c !== btn.dataset.remove);
        renderComparator();
      };
    });
    if (typeof Chart === 'undefined') return;
    if (charts.comp) charts.comp.destroy();
    const allYears = Array.from({ length: 31 }, (_, i) => 2000 + i);
    const datasets = [];
    selectedComp.forEach((code, i) => {
      const s = DATA.country_series[code];
      const col = COMP_PALETTE[i % COMP_PALETTE.length];
      const actMap = Object.fromEntries(s.years.map((y, idx) => [y, s.values[idx]]));
      const fcMap = Object.fromEntries(s.fc_years.map((y, idx) => [y, s.fc_values[idx]]));
      const lastActY = s.years[s.years.length - 1];
      const lastActV = s.values[s.values.length - 1];
      datasets.push({
        label: byCode[code].country_short,
        data: allYears.map(y => actMap[y] ?? null),
        borderColor: col,
        borderWidth: 2.5,
        pointRadius: 0,
        spanGaps: true,
        tension: 0.2
      });
      datasets.push({
        label: byCode[code].country_short + ' (Fcst)',
        data: allYears.map(y => y === lastActY ? lastActV : (fcMap[y] ?? null)),
        borderColor: col,
        borderDash: [5, 5],
        borderWidth: 2,
        pointRadius: 0,
        spanGaps: true,
        tension: 0.2
      });
    });
    charts.comp = new Chart(document.getElementById('chart-comparator'), {
      type: 'line',
      data: { labels: allYears, datasets },
      options: {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              boxWidth: 12,
              filter: item => !item.text.includes('(Fcst)')
            }
          }
        },
        scales: { y: { min: 0, max: 100, ticks: { callback: v => v + '%' } } }
      }
    });
  }

  function renderArchetypesAndMena() {
    if (typeof Chart === 'undefined') return;
    const years = Array.from({ length: 25 }, (_, i) => 2000 + i);
    if (charts.arch) charts.arch.destroy();
    const archDS = DATA.cluster_info.profiles.map(p => {
      const m = Object.fromEntries(DATA.cluster_info.curves[p.archetype].map(d => [d.year, d.mean]));
      return {
        label: `${p.archetype} (${p.n_countries})`,
        data: years.map(y => m[y] ?? null),
        borderColor: ARCH_COLORS[p.archetype],
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.2
      };
    });
    charts.arch = new Chart(document.getElementById('chart-archetypes'), {
      type: 'line',
      data: { labels: years, datasets: archDS },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } } },
        scales: { y: { min: 0, max: 100, ticks: { callback: v => v + '%' } } }
      }
    });

    if (charts.mena) charts.mena.destroy();
    const arab = DATA.countries.filter(c => c.is_arab_world === 1).sort((a, b) => b.latest_pct - a.latest_pct);
    const subCol = { "GCC": "#0F5C6E", "North Africa & Levant": "#D98A2B", "Conflict-Affected": "#C84B31" };
    charts.mena = new Chart(document.getElementById('chart-mena'), {
      type: 'bar',
      data: {
        labels: arab.map(c => c.country_short),
        datasets: [{
          label: 'Latest %',
          data: arab.map(c => c.latest_pct),
          backgroundColor: arab.map(c => subCol[c.arab_subregion] || '#5A6572')
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { min: 0, max: 100, ticks: { callback: v => v + '%' } }, y: { ticks: { font: { size: 9.5 } } } }
      }
    });
  }

  function getFilteredCountries() {
    const q = document.getElementById('search-input').value.trim().toLowerCase();
    const reg = document.getElementById('filter-region').value;
    const tier = document.getElementById('filter-tier').value;
    const arch = document.getElementById('filter-arch').value;
    return DATA.countries.filter(c => {
      if (reg !== 'ALL' && c.region !== reg) return false;
      if (tier !== 'ALL' && c.adoption_tier_latest !== tier) return false;
      if (arch !== 'ALL' && c.archetype !== arch) return false;
      if (q && !(c.country_short.toLowerCase().includes(q) || c.country.toLowerCase().includes(q) || c.country_code.toLowerCase().includes(q))) return false;
      return true;
    }).sort((a, b) => {
      const av = a[sortCol];
      const bv = b[sortCol];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === 'string') return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
      return sortAsc ? av - bv : bv - av;
    });
  }

  function tierClass(t) {
    if (t.startsWith('Mature')) return 'tier-mature';
    if (t.startsWith('Advancing')) return 'tier-advancing';
    if (t.startsWith('Emerging')) return 'tier-emerging';
    return 'tier-nascent';
  }

  function renderTable() {
    const rows = getFilteredCountries();
    const fmt = (v, dec = 1) => v == null ? '—' : Number(v).toFixed(dec);
    document.getElementById('explorer-tbody').innerHTML = rows.map(c =>
      `<tr>
        <td><b>${c.country_short}</b> <span style="color:var(--muted);font-size:11px">(${c.country_code})</span></td>
        <td>${c.region}</td>
        <td class="num">${c.latest_year}</td>
        <td class="num">${fmt(c.baseline_2000_pct)}</td>
        <td class="num"><b>${fmt(c.latest_pct)}</b></td>
        <td class="num">${c.total_gain_pp == null ? '—' : '+' + fmt(c.total_gain_pp)}</td>
        <td class="num">${fmt(c.forecast_2030_pct)}</td>
        <td>${c.archetype}</td>
        <td><span class="tier-tag ${tierClass(c.adoption_tier_latest)}">${c.adoption_tier_latest}</span></td>
        <td class="num">${fmt(c.completeness_pct, 0)}%</td>
      </tr>`
    ).join('');
  }

  function exportCSV() {
    const rows = getFilteredCountries();
    const cols = ['country_code', 'country_short', 'region', 'arab_subregion', 'latest_year', 'baseline_2000_pct', 'latest_pct', 'total_gain_pp', 'forecast_2030_pct', 'archetype', 'adoption_tier_latest', 'completeness_pct'];
    const csv = [cols.join(',')].concat(rows.map(r => cols.map(k => `"${String(r[k] ?? '').replace(/"/g, '""')}"`).join(','))).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'wb_internet_adoption_filtered.csv';
    a.click();
  }

  function applyLang(newLang) {
    lang = newLang;
    document.documentElement.lang = newLang;
    document.documentElement.dir = newLang === 'ar' ? 'rtl' : 'ltr';
    document.getElementById('btn-en').classList.toggle('active', newLang === 'en');
    document.getElementById('btn-ar').classList.toggle('active', newLang === 'ar');
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const k = el.dataset.i18n;
      if (I18N[newLang][k]) el.textContent = I18N[newLang][k];
    });
    const playBtn = document.getElementById('play-btn');
    playBtn.textContent = animTimer ? I18N[newLang].pause : I18N[newLang].play;
    renderKPIs();
  }

  function bindEvents() {
    document.getElementById('btn-en').onclick = () => applyLang('en');
    document.getElementById('btn-ar').onclick = () => applyLang('ar');
    const slider = document.getElementById('year-slider');
    slider.oninput = () => renderMap(Number(slider.value));
    document.getElementById('map-region-filter').onchange = () => renderMap(Number(slider.value));
    document.getElementById('play-btn').onclick = () => {
      const btn = document.getElementById('play-btn');
      if (animTimer) {
        clearInterval(animTimer);
        animTimer = null;
        btn.textContent = I18N[lang].play;
      } else {
        btn.textContent = I18N[lang].pause;
        animTimer = setInterval(() => {
          let y = Number(slider.value) + 1;
          if (y > 2024) y = 2000;
          slider.value = y;
          renderMap(y);
        }, 480);
      }
    };
    ['mean', 'median', 'bal'].forEach(m => {
      const el = document.getElementById('btn-mode-' + m);
      el.onclick = () => {
        regMode = m === 'bal' ? 'balanced' : m;
        ['mean', 'median', 'bal'].forEach(x => document.getElementById('btn-mode-' + x).classList.toggle('active-tab', x === m));
        renderRegionalChart();
      };
    });
    document.getElementById('comp-add-btn').onclick = () => {
      const code = document.getElementById('comp-add-select').value;
      if (selectedComp.length < 6 && !selectedComp.includes(code)) {
        selectedComp.push(code);
        renderComparator();
      }
    };
    ['search-input', 'filter-region', 'filter-tier', 'filter-arch'].forEach(id => {
      document.getElementById(id).addEventListener('input', renderTable);
      document.getElementById(id).addEventListener('change', renderTable);
    });
    document.getElementById('export-csv-btn').onclick = exportCSV;
    document.querySelectorAll('#explorer-table thead th').forEach(th => {
      th.onclick = () => {
        const col = th.dataset.col;
        if (sortCol === col) sortAsc = !sortAsc;
        else { sortCol = col; sortAsc = col === 'country_short' || col === 'region'; }
        renderTable();
      };
    });
  }

  window.addEventListener('DOMContentLoaded', () => {
    initDropdowns();
    renderKPIs();
    renderBadges();
    renderTable();
    bindEvents();
    const waitLibs = (tries = 0) => {
      if ((typeof Plotly !== 'undefined' && typeof Chart !== 'undefined') || tries > 20) {
        renderMap(2024);
        renderRegionalChart();
        renderBetaChart();
        renderComparator();
        renderArchetypesAndMena();
      } else {
        setTimeout(() => waitLibs(tries + 1), 150);
      }
    };
    waitLibs();
  });
})();
</script>
</body>
</html>
"""


def build_dashboard() -> dict:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    summary_text = (PROCESSED_DIR / "analytics_summary.json").read_text(encoding="utf-8")
    # Ensure strict JSON validity with zero NaN/Infinity tokens
    parsed = json.loads(summary_text)
    compact = json.dumps(parsed, separators=(",", ":"), allow_nan=False).replace("</script>", "<\\/script>")
    html = HTML_TEMPLATE.replace("__EMBEDDED_DATA__", compact)
    DASH_PATH.write_text(html, encoding="utf-8")

    # Validate inline JS syntax via node --check
    scripts = re.findall(r"<script>(.*?)</script>", html, re.DOTALL)
    js_ok = False
    js_err = ""
    if scripts:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(scripts[-1])
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run(["node", "--check", str(tmp_js)], capture_output=True, text=True)
            js_ok = res.returncode == 0
            js_err = res.stderr.strip()
        finally:
            tmp_js.unlink(missing_ok=True)

    size_kb = DASH_PATH.stat().st_size // 1024
    print(f"[DASHBOARD] Saved {DASH_PATH.name} ({size_kb} KB) | JS syntax ok={js_ok}")
    if not js_ok:
        raise RuntimeError(f"Dashboard JS syntax error: {js_err}")
    return {"path": str(DASH_PATH), "size_kb": size_kb, "js_syntax_ok": js_ok}


if __name__ == "__main__":
    build_dashboard()
