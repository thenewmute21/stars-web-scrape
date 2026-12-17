# Postmortem (Phase 6)

*Run 2026-12-17. Companion files: `data/derived/spot_checks.csv` and `data/derived/splice_checks.csv`, made by `code/10_spot_checks.py` and `code/11_splice_checks.py`.*

## 1. Spot checks: 23 headline values re-read from the raw downloads

`code/10_spot_checks.py` re-reads each number from the **raw** file, not from the clean or derived layers, and compares it with the value the report states. **All 23 pass.**

| # | Claim in report | Stated | From raw | Raw file |
|---|---|---|---|---|
| 1 | Redfin US % more sellers than buyers, Nov 2026 | 72.6 | 72.61 | redfin …/buyers_and_sellers/monthly/country.csv |
| 2 | Same, Nov 2025 | 46.4 | 46.36 | same |
| 3 | Nov 2026 is the series maximum (2013+) | 72.61 | 72.61 | same |
| 4 | Riverside metro gap, Nov 2026 | 93.63 | 93.63 | …/top_50_metros.csv |
| 5 | San Diego metro gap, Nov 2026 | 46.98 | 46.98 | same |
| 6 | Share of actives with a price drop, Nov 2026 (SA) | 20.3 | 20.32 | redfin …/price_drops/monthly/country.csv |
| 7 | NAR existing-home sales, Nov 2026 | 3.49M | 3.49M | fred/EXHOSLUSM495S.csv |
| 8 | NAR existing-home sales, Jul 2010 (current vintage) | 3.45M | 3.45M | nar_history/github/te_existing_home_sales_vechenn.csv |
| 8.1 | Same month, first print (context) | 3.83M | 3.83M | nar_history/quoted_figures.csv |
| 9 | 30-yr rate, 1980–82 monthly-average peak | 18.45 | 18.45 | fred/MORTGAGE30US.csv |
| 10 | 30-yr rate, 2022–26 monthly-average peak | 7.62 | 7.62 | same |
| 11 | Unemployment peak 1980–82 | 10.8 | 10.8 | fred/UNRATE.csv |
| 12 | Unemployment peak 2006–12 | 10.0 | 10.0 | same |
| 13 | New-home months' supply, worst 3-mo, 2008 window | 11.6 | 11.6 | fred/MSACSR.csv |
| 14 | New-home sales, worst 3-mo, 2008 window | 289k | 289.3k | fred/HSN1F.csv |
| 15 | NY Fed new foreclosures, 2026Q3 | 61.9k | 61.9k | nyfed/hhd_c_report_2026q3.xlsx (p.17) |
| 16 | NY Fed new foreclosures, 2008–11 peak quarter | 566.2k | 566.2k | same |
| 17 | Shiller real price drawdown, 2006–12 | −35.7% | −35.69% | shiller/Fig3-1.xls |
| 18 | C.A.R. CA months' supply (UII), max 1990–96 (3-mo) | 16.3 | 16.33 | car/history/UnsoldInventoryIndex….xlsx |
| 19 | Same, max 2006–12 (3-mo) | 15.2 | 15.17 | same |
| 20 | C.A.R. CA median days on market, max 2006–12 (3-mo) | 70 | 69.5 | car/history/MedianTimeonMarket….xlsx |
| 21 | Same, max 2022–26 (3-mo) | 36 | 36.0 | same |
| 22 | NAR distressed share, 2008–12 peak (quoted) | ~40% | 45% (single month) | nar_history/quoted_figures.csv |

What the first pass caught: five checks failed before their definitions were aligned. These were checker errors, not report errors, and they matter for wording:
- **C.A.R. peaks (checks 18–21)** in the downturn table are **3-month averages**. Single-month peaks are higher: the CA UII single-month peak was 18.8 in 1990–96 and 16.6 in 2006–12. The table's column labels say "3mo". Findings line "California months' supply peaked at 16.3" should be read as a 3-month average.
- **NAR Jul 2010 (check 8)** is the post-benchmark (current) value. The first print was 3.83M. NAR re-benchmarked 2007–2010 in Dec 2011.
- **Distressed share (check 22):** the report's "40%" is the worst 3-month average of the quoted months. The single-month peak was 45%.

## 2. Splice and vintage checks

| Overlap | Months | Mean diff | Max abs diff | Verdict |
|---|---|---|---|---|
| NAR sales: FRED vs NAR release PDFs | 13 | 0.00% | 0.00% | Identical |
| NAR months' supply: FRED vs NAR PDFs | 13 | 0.00% | 0.00% | Identical |
| New-home months' supply: Census workbook vs FRED MSACSR | 766 | 0.00% | 0.00% | Identical |
| C.A.R. UII / median price / DOM: releases (c_) vs history workbooks (e_), CA + 3 counties | 35 each | ≤0.11% | ≤4.0% | Consistent. Tiny differences in CA and Riverside are revisions |
| NAR months' supply (f_, mixed vintages) vs Fed Board single-family months' supply, 2006–10 | 38 | +3.0% | 15.8% | Different coverage; corr 0.95 |
| Redfin US gap: article quotes vs Data Center CSV | 25 | −4.9 pp | 11.7 pp | Articles quote earlier vintages or NSA values. **The report uses the CSV only** |

**Splices the report avoids or flags:**
- **NAR 2006–2012 vs today:**
  - Sales are on the post-benchmark basis, so they compare like-for-like with today.
  - Pre-Dec-2011 inventory and months' supply are mostly first prints, about 14% above the current history.
  - Even after a 14% haircut, the 2010 peak of about 10.8 months is more than twice today's 4.97, so the verdict holds.
- **No series is spliced across sources.** Each source keeps its own column, and comparisons are within-source: C.A.R. vs C.A.R., Census vs Census, NAR vs NAR.
- **Redfin revised Nov 2025 from 37.2% (as published then) to 46.4%** (current CSV). So the brief's "46.4% for Nov 2025" is the revised value, and year-over-year comparisons should use the CSV.

## 3. Re-run from scratch

`02_build_panel → 03_proxy_backcast → 04_scorecard_sai → 06_analysis` were re-run on the cached raw files. Results:
- The scorecard, verdicts, SAI results, analysis results, decomposition and downturn tables came out **byte-identical**.
- `proxy_backcast_results.json` changed in one way: the NAR history file had arrived after the last run, so **a NAR existing-home backcast was produced for the first time** (see §4).
- Lesson: the analysis scripts import `code/common.py`, so they must run as `python3 code/X.py`, not with `-I`. The README now says so.

## 4. The strongest counter-argument, and where it lands

> *"Today **is** worse than 2008 on the thing that matters to sellers: there are fewer buyers per seller than ever measured. Sales are at 2010 lows, affordability is the worst on record, and your 2008 'gap' is an invented number."*

What's right about it:
1. **The gap record is real within its series** (72.6%, the maximum of 167 readings).
2. **Sales volume is at 2010 levels:**
   - Nov 2026 is 3.49M SAAR, vs the Jul 2010 low of 3.45M.
   - The 3-month average, 3.73M, is within 2% of the 2010 trough.
   - This is a near-tie, and the report says so.
3. **Affordability:**
   - It is at or near its all-time worst nationally (2023-10).
   - In the Inland Empire it is worse than in the 2008 window.
4. **The 2008 gap is an estimate.** The new re-run shows how fragile it is:
   - The pre-registered proxy (Census new-home supply) puts the worst 2008 3-month at **35.5**. Today's 69.2 clears the 80% band's upper edge (67.8) by only 1.3 pts.
   - The **NAR existing-home** proxy, which fits the Redfin universe better, puts it at **69.8 (80% band 18–133)**. That is a tie. And every window month is extrapolated beyond the 2013–26 fit range.
   - So the one dimension the US scored "worse" on **is not robust**. We disclosed this; we did not re-score it, because swapping the scored metric after seeing results is what the premortem forbids.

Why it doesn't overturn the verdict:
- The premortem defines a seller's market by four dimensions plus a falsification clause, not by one survey ratio.
- On inventory, days on market, price declines and distress, 2008 was worse by 2–10×, under every window variant tested (`robustness_2008_windows.csv`).
- The buyer-strike decomposition (buyers −42%, sellers −4% vs 2017–19) explains *why* the ratio is extreme while inventory is not.

**Where the counter-argument is right** and agents should concede it, in the playbook's "safe" wording:
- "fewest buyers per seller in Redfin's data"
- "sales at 2010 levels"
- "worst affordability on record"

## 5. Precision of "worst ever" claims

| Claim | Precise scope | Safe? |
|---|---|---|
| "Record gap between sellers and buyers" | Redfin series, **Jan 2013 onward** only | Yes, with "since 2013" |
| "Record share of price cuts" | Redfin, **2012 onward**. Zillow's 25.4% is just below its own Sep 2026 record (2018+) | Yes, with "since 2012" |
| "Fewest sales since the Great Recession" | NAR **Jul 2010**. 2013–25 checked with Redfin's SA count | Yes |
| "Worse than 2008" | Disproved (US and every SoCal county) | **No** |
| "Worst on record" | Disproved: 1981 rates, 1990s CA inventory and 2008 distress were all worse | **No** |
| "Worst affordability ever" | National PTI and C.A.R. HAI: low in 2023-10. Today is slightly better | Say "near the worst on record" |
| "Weakest seller's market since 2012" | Extended SAI minimum under equal and rank weights. PCA weights put the low in Mar 2012 | Say "since about 2012" |
| SoCal months' supply "highest since…" | OC: since 2020-07. Riverside: since 2019-04. **San Bernardino: since 2011-07** | Yes, county-specific |

## 6. Forecast calibration

From the `05_forecast.py` backtest (rolling origins 2016-01..2024-06, every 6 months):
- **No model dominates.** Analogs are worst on 8 of 10 series.
- **Nominal 80% bands under-cover:** median 65% across models, and the ensemble's 65–76%. So the published bands understate uncertainty by roughly a fifth; read them as about 65–75% intervals.
- 12-month ensemble error:
  - US sales 5.7% MAPE; US price 3.2%; US months' supply 9.6%
  - SoCal price 3.5%; SoCal months' supply 19.0%
  - US gap 6.9 pp MAE; SoCal gap 14.0 pp
- **Scenario separation is modest.** The scenarios differ mainly in sales and rates. Price paths sit within a few percent of each other in 2027 (US Bear vs Base about −0.7%; SoCal about −5%). That is because 2012–26 contains no recession and the overlay borrows 1976–2019 elasticities.
  - The Bear case should be read as "a weaker year", not "a 2008 replay".
  - No scenario produces 2008-scale inventory or distress.
- Against the consensus (Redfin, NAR, C.A.R., Zillow), our base case is more bearish on 10 of 16 comparisons, mainly because the late-2026 exit rate is weak (pendings −14% YoY).
- **Recheck dates:**
  - Score the 2027 forecast in Jan 2028 against realised annual values.
  - Track the bull, base and bear triggers monthly (`output/forecast_notes.md`).

## 7. Compliance

| Item | Check | Result |
|---|---|---|
| CRMLS licence | Accessed via the agency's own IDX gateway (server-side Trestle) | ✅ The agency holds written confirmation that its CRMLS/Trestle data may be used for this analysis (stated by the agency, 2026-12-17). Publication stays aggregate-only per the study brief. |
| Listing-level data | `data/clean/d_*` and `data/raw/` are gitignored. The `git check-ignore` test passed | ✅ Not committed |
| Small cells | Every published CRMLS aggregate has n ≥ 10. ZIP rows below the threshold are blanked | ✅ min n = 10 |
| PII / agent data | No agent, office, address, listing-key, name, phone, email or coordinate columns in any published CRMLS file | ✅ |
| Pending definition | Pendings = CRMLS Pending + Active Under Contract (pulled 2026-12-17), matching Realtor.com | ✅ 96–115% of Realtor.com's count in every county (was 27–62% short before the fix) |
| Gateway security | The gateway answers unauthenticated requests (an open proxy to the MLS feed) | ⚠️ Flagged to the user as a separate task |
| Fair Housing | Segments are price tier, property type and geography only. No demographic or neighbourhood-character language. The playbook has a Fair Housing section | ✅ |
| Disclaimers | Report, deck and playbook all carry "not investment or legal advice; estimates labelled" | ✅ |
| Data honesty | Quoted (second-hand) values are labelled. Estimates are labelled ESTIMATE. Gaps are listed in `gaps.md` | ✅ |

## 8. What went wrong / what I'd do differently

1. **The NAR history arrived after the scorecard was written.** It changed the robustness picture for the one "worse" dimension. Lesson: run the re-run (§3) *before* drafting conclusions, not after.
2. **Checker definitions drifted from the report's** (3-month vs single-month, data vintage). Every number in the report should carry its window and vintage. Both are now in the table labels.
3. **The forecast scenarios are too close together on price.** Next time, build a recession analog from pre-2012 regional data, not a post-2012 ensemble with borrowed elasticities.
4. **The CRMLS mirror starts Jul 2026**, so tier and segment history isn't possible. A sold-history pull (CRMLS from 2012) would allow a tier-level 2012–26 comparison.

## 9. Open questions

- Does Redfin's buyer estimate (tour and offer activity) have a structural break around 2023? The residual drift (+31 pts, p < 1e-9) suggests one. Redfin's methodology notes don't say. Ask Redfin Research.
- A NAR months' supply history on the current benchmark (NAR Research sells it) would tighten the existing-home backcast.
- MBA, Fannie Mae and UCLA forecasts weren't retrievable (blocked), so the consensus comparison is partial.

## 10. Refresh schedule

| Data | Release | Action |
|---|---|---|
| Redfin buyers/sellers, price drops | Monthly, ~1st week | Re-run 01b → 04, 07 |
| NAR existing-home sales | ~3rd week monthly | 01a (FRED), 01c_nar |
| C.A.R. county sales/UII | ~3rd week monthly | 01c_car → 04 SoCal |
| Census new-home sales | ~4th week monthly | 01a |
| Case-Shiller | Last Tuesday monthly (2-month lag) | 01a |
| NY Fed CCP / NMDB | Quarterly | 01a |
| CRMLS snapshot | Monthly | 01d → 03d (aggregates only) |
| Full report rebuild | Quarterly, or when a trigger in `forecast_notes.md` fires | 02 → 09, deck |
