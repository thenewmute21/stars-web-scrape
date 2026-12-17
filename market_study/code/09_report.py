"""Phase 5: assemble output/Market_Report.html (self-contained: charts embedded as PNG, links to interactive HTML)
and print it to output/Market_Report.pdf with the pre-installed Chromium (Playwright)."""
from __future__ import annotations

import base64
import json

import markdown
import pandas as pd

from common import CHARTS, DERIVED, OUT, ROOT

v = json.loads((DERIVED / "scorecard_verdicts.json").read_text())
sh = json.loads((DERIVED / "shiller_summary.json").read_text())
pb = json.loads((DERIVED / "proxy_backcast_results.json").read_text())
an = json.loads((DERIVED / "analysis_results.json").read_text())


def img(name, caption=""):
    b = base64.b64encode((CHARTS / f"{name}.png").read_bytes()).decode()
    return (f'<figure><img src="data:image/png;base64,{b}" alt="{caption or name}"/>'
            f'<figcaption>{caption} <a href="charts/{name}.html">Interactive version</a> · '
            f'<span class="tag">{"ESTIMATE" if any(k in name for k in ("forecast", "extended", "backcast")) else "published / derived"}</span></figcaption></figure>')


def md(text):
    """Markdown -> HTML. Demote headings one level (report owns h2) and ensure a blank line before lists/tables."""
    import re
    out, prev = [], ""
    for line in text.splitlines():
        if re.match(r"^#{1,5} ", line):
            line = "#" + line
        is_block = bool(re.match(r"^\s*([-*]|\d+\.) ", line)) or line.lstrip().startswith("|")
        prev_block = bool(re.match(r"^\s*([-*]|\d+\.) ", prev)) or prev.lstrip().startswith("|") or prev.startswith("   ")
        if is_block and prev.strip() and not prev_block:
            out.append("")
        out.append(line)
        prev = line
    return markdown.markdown("\n".join(out), extensions=["tables", "sane_lists"])


def table(df, cols, fmt=None):
    fmt = fmt or {}
    h = "<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cols.values()) + "</tr></thead><tbody>"
    for _, r in df.iterrows():
        h += "<tr>" + "".join(f"<td>{fmt[c](r[c]) if c in fmt and pd.notna(r[c]) else ('' if pd.isna(r[c]) else r[c])}</td>" for c in cols) + "</tr>"
    return h + "</tbody></table>"


findings = (ROOT / "Findings.md").read_text()
playbook = (ROOT / "Agent_Playbook.md").read_text()
down = pd.read_csv(DERIVED / "downturn_comparison.csv")
dsel = down.set_index("episode")[[c for c in down.columns if c not in ("episode", "window", "us_dd_peak", "us_dd_trough", "us_nh_ms_month", "mort_month", "ca_uii_month")]].T
dsel = dsel.map(lambda x: "" if pd.isna(x) else f"{x:,.1f}").reset_index().rename(columns={"index": "Metric"})
rec = pd.read_csv(DERIVED / "source_reconciliation.csv")
lead = pd.read_csv(DERIVED / "leading_indicators.csv")
rsm = (OUT / "crmls_segments.md").read_text().split("## Rancho Santa Margarita (ZIPs 92688 + 92679)", 1)[1]
fc = (OUT / "forecast_notes.md").read_text().split("## Scenarios", 1)[1].replace("## ", "### ")

css = """
body{font-family:Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;color:#191919;max-width:1080px;margin:0 auto;padding:32px 28px;line-height:1.5;font-size:15px}
h1{font-size:30px;margin:0 0 6px} h2{font-size:22px;margin-top:42px;border-bottom:2px solid #e6e6e6;padding-bottom:6px} h3{font-size:17px;margin-top:26px}
.sub{color:#666;margin-bottom:22px} .verdict{background:#f4f8fd;border-left:5px solid #257de0;padding:14px 18px;margin:18px 0;border-radius:4px}
.verdict.no{border-left-color:#f47230;background:#fff6f0}
table{border-collapse:collapse;width:100%;font-size:13px;margin:12px 0} th,td{border-bottom:1px solid #e6e6e6;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f3f5f8} figure{margin:22px 0;page-break-inside:avoid} figure img{width:100%;border:1px solid #eee}
figcaption{font-size:12px;color:#666;margin-top:4px} .tag{background:#eef1f5;border-radius:3px;padding:1px 6px;font-size:11px}
.legend-box{font-size:13px;background:#fafafa;border:1px solid #eee;padding:10px 14px;border-radius:4px}
code{font-size:12px;background:#f3f3f3;padding:1px 4px;border-radius:3px}
@media print{body{max-width:none;padding:0 6mm;font-size:11.5px} h2{page-break-before:always} h2.first{page-break-before:avoid} a{color:#191919;text-decoration:none}}
"""
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Is today worse for sellers than 2008? — Market Report, Dec 2026</title>
<style>{css}</style></head><body>
<h1>Is today a worse seller's market than 2008?</h1>
<div class="sub">National and Southern California market study · data through Nov 2026 · prepared 2026-12-17 · every figure traces to <code>sources_log.csv</code></div>

<div class="verdict no"><b>Verdict: No.</b> On the pre-registered test, the claim is <b>disproved</b> nationally (the falsification clause is triggered) and in all six SoCal counties.
Today <i>is</i> the weakest seller's market of the Redfin era. Redfin's gap is at a record 72.6% (Nov 2026, series since 2013), and the share of listings with a price drop (20.3%) is the highest since 2012.
But inventory, days on market, price declines and distress are all far milder than in 2007–2011. The record gap is a buyer strike, not a seller flood.</div>

<div class="legend-box"><b>How to read this report.</b> Solid lines = published data. Dashed lines with shaded bands = model <b>ESTIMATES</b> (backcasts, forecasts; band = 80% interval).
"2008 window" = the worst 3-month reading of each metric between Jul 2007 and Dec 2011 (the toughest benchmark for "better than 2008"). Colours: blue = today / 2022 cycle; orange = 2006–12 cycle; aqua = earlier cycle.
Annotations mark the 2008 peak, COVID (2020) and the 2022 rate shock.</div>

<h2 class="first">1. The three charts that answer the question</h2>
{img("redfin_extended_us", "Figure 1. Redfin's sellers-vs-buyers gap (published 2013–2026) and a proxy backcast to 2000.")}
{img("scorecard_table", "Figure 2. Pre-registered scorecard, US and Orange County.")}
{img("buyers_sellers_decomposition", "Figure 3. What's behind the record gap: buyers down ~40%, sellers flat to down.")}

<h2>2. Findings</h2>
{md(findings.split("\n", 3)[3])}

<h2>3. Then vs now: price, liquidity, distress</h2>
{img("event_study_us", "Figure 4. US event study aligned at the real-price peak.")}
{img("price_real_nominal_drawdown", "Figure 5. Real vs nominal prices and real drawdowns.")}
<p>Long-run context (Shiller, 1890+): US real home prices are {sh['current_drawdown_from_2022_peak_pct']:.1f}% below the May 2022 peak, against {sh['drawdown_2006_2012_pct']:.1f}% in 2006–12, the largest real drawdown since monthly data began in 1953. Real prices remain {sh['latest_vs_long_run_1890_1999_avg_pct']:.0f}% above their 1890–1999 average.</p>
{img("distress_then_vs_now", "Figure 6. Distress, then vs now.")}
{img("lockin_distribution", "Figure 7. Mortgage-rate lock-in.")}
{img("rates_vs_sales", "Figure 8. Mortgage rates vs sales (stacked panels, no dual axis).")}
{img("sai_us", "Figure 9. Seller Advantage Index, US, 1991–2026.")}

<h3>Downturn comparison</h3>
<p>Peak-to-trough or peak values within each episode window. Real = CPI-deflated. Blank = no data for that episode.</p>
{table(dsel, {c: c for c in dsel.columns})}

<h2>4. Southern California</h2>
{img("redfin_extended_socal", "Figure 10. SoCal metro gaps: published 2016+ and backcast from C.A.R. county months' supply.")}
{img("socal_uii_heatmap", "Figure 11. County months' supply by year, 1990–2026.")}
{img("event_study_socal_inventory", "Figure 12. SoCal inventory, three cycles aligned at the price peak.")}
{img("event_study_socal_price", "Figure 13. SoCal real prices, three cycles.")}
{img("sai_socal", "Figure 14. Seller Advantage Index by county.")}

<h3>Segments (CRMLS, current snapshot)</h3>
{img("seg_months_supply_by_tier", "Figure 15. Months' supply by price tier.")}
{img("seg_months_supply_by_type", "Figure 16. Months' supply by property type.")}
{img("seg_price_cut_share_by_tier", "Figure 17. Price-cut share by tier.")}
{img("seg_county_heatmap", "Figure 18. County × tier months' supply.")}
{img("seg_oc_cities", "Figure 19. Orange County cities, including Rancho Santa Margarita.")}
{md("### Rancho Santa Margarita (92688 + 92679)" + rsm)}

<h2>5. Methods, validation and robustness</h2>
<h3>Redfin-style proxy</h3>
<p>US: the gap regressed on ln(active ÷ pending), 2013–2026, gives R² {pb['national']['active_to_pending']['fits']['log']['r2']:.2f}, RMSE {pb['national']['active_to_pending']['fits']['log']['rmse']:.1f} pts and blocked-CV RMSE {pb['national']['active_to_pending']['fits']['log']['cv_rmse']:.1f}.
Active ÷ pending leads the gap by about 5 months (r = {pb['national']['active_to_pending']['lag']['corr']:.2f}). The backcast needs a pre-2012 predictor, so it uses Census new-home months' supply: R² {pb['national']['newhome_months_supply']['fits']['log']['r2']:.2f}, indicative only.
SoCal: each metro's gap is regressed on its county's C.A.R. Unsold Inventory Index plus month effects. R² ranges from {min(v2['fits']['log']['r2'] for v2 in pb['socal'].values()):.2f} to {max(v2['fits']['log']['r2'] for v2 in pb['socal'].values()):.2f}, and the gap moves within a month of inventory.
Three functional forms are used (log, linear, inverse/saturating). The inverse form is the conservative lower bound because 2007–08 inventory lies far outside the fitted range.</p>
<p><b>Structural break.</b> CUSUM rejects a stable gap–fundamentals relationship (p &lt; 1e-20). A post-2023 intercept shift of {an['structural_breaks']['post2023_intercept_shift_pts']['coef']:.0f} pts is significant (HAC p &lt; 1e-9).
Breakpoints in the US gap (PELT): {', '.join(an['structural_breaks']['rf_gap_US'])}. Breakpoints in the SAI: {', '.join(an['structural_breaks']['sai_equal_US'])}.</p>
<h3>Seller Advantage Index</h3>
<p>The index combines z-scores across four lenses: supply/demand, speed/liquidity, pricing, and affordability. Distress is a separate fifth lens. Weights are equal, PCA (PC1) or rank-based.
The three weightings agree. Today's national SAI is at about the 17th–23rd percentile since 1991, far above the 2008–09 trough. The Redfin-era version (2012+) is at its low.</p>
<h3>Leading indicators</h3>
{table(lead.round(3), {"target": "Target", "indicator": "Indicator", "best_lead_months": "Lead (months)", "corr_at_best_lead": "Corr.", "granger_min_p_lags1to6": "Granger p (min, lags 1–6)"})}
<h3>Source reconciliation (US, latest)</h3>
<p>Different sources measure different things. Redfin counts all homes listed with brokerages. NAR covers existing homes. Census covers new homes only. Realtor.com DOM is for active listings, while Redfin's is for homes that went under contract. All sources agree on direction.</p>
{table(rec.round(2), {"concept": "Concept", "source": "Source", "latest": "Latest", "month": "Month"})}
<h3>Robustness</h3>
<p>The 2008 window was tested five ways: the pre-registered worst 3 months, the worst single month, the calendar-2008 average, the same months (Sep–Nov) of 2008, and the least-bad 3 months of 2008. No core metric turns worse today under any of them (<code>robustness_2008_windows.csv</code>).
STL seasonal adjustment versus raw 3-month averages does not change any sign.</p>

<h2>6. Outlook 2027–2029 (ESTIMATES)</h2>
{img("forecast_probabilities", "Figure 20. Scenario probabilities.")}
{img("forecast_fan_us_sales", "Figure 21. US sales forecast.")}
{img("forecast_fan_us_price", "Figure 22. US price forecast.")}
{img("forecast_fan_socal_price", "Figure 23. SoCal price forecast.")}
{img("forecast_fan_months_supply", "Figure 24. Months' supply forecast.")}
{md("### Scenarios, triggers and consensus" + fc)}

<h2>7. Agent playbook</h2>
{md(playbook)}

<h2>8. Data, gaps and compliance</h2>
<p>Sources (616 entries with URL, access date and series ID): <code>sources_log.csv</code>. Gaps and substitutes: <code>gaps.md</code>. Dictionary: <code>data_dictionary.md</code>. Pre-mortem and pre-registered test: <code>00_premortem.md</code>. Post-mortem: <code>99_postmortem.md</code>. Code: <code>code/</code> (see README).</p>
<p><b>MLS data.</b> CRMLS data was accessed through the agency's own IDX gateway. Only aggregates are published; every cell has n ≥ 10. No addresses, agent, brokerage or personal data appear anywhere in this report. An IDX licence is a display licence, so confirm with CRMLS that analytic use is permitted before external distribution.
<b>Fair Housing:</b> this report describes market conditions only and makes no statements about neighbourhood demographics.</p>
<p class="sub"><i>Disclaimer: market statistics are aggregates from public sources and CRMLS data as of the dates shown, deemed reliable but not guaranteed. Forecasts are estimates, not guarantees. Not legal, tax or financial advice. Equal Housing Opportunity.</i></p>
</body></html>"""
(OUT / "Market_Report.html").write_text(html)

import os  # noqa: E402
import subprocess  # noqa: E402

chrome = os.environ.get("BROWSER_PATH", "/opt/pw-browsers/chromium")
subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={OUT / 'Market_Report.pdf'}", (OUT / "Market_Report.html").as_uri()],
               check=True, capture_output=True, timeout=300)
print("ok", (OUT / "Market_Report.html").stat().st_size, (OUT / "Market_Report.pdf").stat().st_size)
