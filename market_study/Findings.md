# Findings: is today a worse seller's market than 2008?

*Data through Nov 2026 (US). SoCal data through Oct 2026 (C.A.R.) and Nov 2026 (Redfin). CRMLS snapshot as of 2026-12-17. Prepared 2026-12-17.*
*Every number traces to `sources_log.csv`. Model outputs are labelled **ESTIMATE**.*

## Bottom line

**No.** Nationally and in Southern California, the late-2026 market is **not** a worse seller's market than 2008. It is not the worst on record either.

It is the **worst seller's market of the Redfin era (2012/13 onward)**, and existing-home **sales volume is back at Great-Recession levels** (Nov 2026: 3.49M SAAR, the lowest since Jul 2010). It is the worst of the Redfin era on three measures:
- Redfin's sellers-vs-buyers gap
- the share of listings with a price drop
- an index of Redfin-era market conditions

Four things make it unlike 2008:
1. Today's imbalance comes almost entirely from **buyers dropping out**, not from a flood of sellers.
2. Distress is a small fraction of 2008 levels.
3. Inventory and days on market are a third to a fifth of the 2008 peaks in SoCal.
4. Real prices are down about 5% from peak, not 35%.

Our pre-registered test, written before any data was examined, returns:
- **US: Disproved.** The falsification clause is triggered: months' supply, days on market and distress are all better than in the 2008 window. Mechanical dimension scoring alone would say "Partially proved", but only on the Redfin gap, a low-confidence dimension. That one "worse" result does not survive switching the backcast to NAR existing-home supply, which gives a tie.
- **Every SoCal county, the SoCal region and California: Disproved.** 0 of 4 dimensions are worse.

A defensible line: *"The widest seller–buyer imbalance in Redfin's 13-year dataset, driven by a buyer strike, with far lower distress, stable equity and a fraction of 2008's inventory."*

## Verdict by dimension (pre-registered rules, `00_premortem.md`)

Comparisons are today's 3-month average against the worst 3-month average of 2007-07 to 2011-12. That 2008 window is the most favourable possible test for "worse than 2008".

| Dimension (weight) | US | SoCal (all 6 counties) | Key evidence |
|---|---|---|---|
| Liquidity (30%) | **Disproved**, 0/6 worse, but sales volume is a near-tie | **Disproved**, 0/3 worse in every county | NAR existing-home months' supply is 5.0 vs 11.7. US new-home months' supply is 8.6 vs 11.6, and new homes take a median 2.9 months to sell vs 13.9. **NAR existing-home sales are 3.73M SAAR (Sep–Nov 3-mo avg) vs 3.66M at the Jul–Sep 2010 trough, within 2%.** OC months' supply is 3.1 vs 17.4, and DOM 26 vs 87 days. Riverside is 4.3 vs 24.8 months. |
| Pricing power (25%) | **Disproved**, 0/3 worse | **Disproved** | Real YoY: Case-Shiller −1.4% vs −13.7%. SoCal real median YoY ranges from +2.2% (San Diego) to −4.2% (Ventura), vs −32% to −44% in 2008. |
| Supply imbalance (25%) | **Worse on the published gap, low confidence and not robust.** Published 69.2 (Sep–Nov 3-mo avg) vs a backcast 2008 estimate of 35.5, just outside the 80% band (upper edge 67.8). The same test using NAR existing-home months' supply gives a 2008 estimate of 69.8 (80% band 18–133): a tie. | **Disproved.** Every metro's published gap is inside or below the 80% band of the most conservative 2008 backcast | The US proxy explains only 25% of the gap's variance. The gap–fundamentals link breaks after 2023 (see below). Comparing model to model, 2008 was larger everywhere. |
| Financial stress (20%) | **Disproved**, 0/5 worse | **Disproved** (state-level proxies) | 90+ day delinquency is 1.0% vs 4.6% (NMDB). The distressed share of sales is 2.3% vs 40% (NAR). New foreclosures are 62k/qtr vs 566k/qtr (NY Fed). Underwater share is 2.1% vs 26% (Cotality, quoted). California 90+ delinquent balances are 0.65% vs 13.2%. |
| **Overall** | **Disproved** (falsification clause). Scoring alone: "Partially", 25% of weight, low confidence | **Disproved** | |

**Robustness.** The 2008 window was also defined four other ways:
- worst single month
- the calendar-2008 average
- the same months (Sep–Nov) of 2008
- the *least* bad 3-month stretch of 2008

Under every definition, none of the eight core metrics turns worse today (`robustness_2008_windows.csv`). The SAI conclusion holds under equal, PCA and rank weights.

## Is it the worst *ever recorded*? Claim-by-claim

| Claim | True? | Exact basis |
|---|---|---|
| "Most sellers relative to buyers on record" | **Yes, within Redfin's series.** | Redfin US gap 72.61% in Nov 2026, the maximum of 167 monthly SA readings since Jan 2013. San Diego metro (46.98%, Nov 2026) and Riverside metro (peak 100.96% in Oct 2026; 93.63% in Nov) are also at their 2016+ records. **Not** a record for LA (peak 89.4% in Apr 2020) or Anaheim/OC (85.6% in Feb 2019). |
| "Most price cuts on record" | **Yes, within 2012+.** | Redfin share of active listings with a price drop is 20.3% (SA, Nov 2026), the maximum since 2012-03. Zillow's 25.4% is just below its own Sep 2026 record (series from 2018). |
| "Worst market for sellers since 2012" | **Mostly yes.** | The Redfin-era SAI (2012+ components) hit its low in Nov 2026 under equal and rank weights. Under PCA weights the low is Mar 2012. |
| "Fewest home sales since the Great Recession" | **Yes.** | NAR existing-home sales were 3.49M SAAR in Nov 2026. That is the lowest month since Jul 2010 (3.45M). Our NAR monthly file covers 1999–2012 and Nov 2025 onward; for 2013–2025, Redfin's seasonally adjusted homes-sold count has no month below Nov 2026. The 3-month average of 3.73M is within 2% of the Jul–Sep 2010 trough (3.66M). |
| "Worse than 2008" | **No** | See the scorecard above. Sales volume is the one liquidity metric at 2008-like levels, and it is still not below the trough. |
| "Worst since the 1980s or 1990s" | **No** | In 1981 the 30-year rate peaked at 18.4%. In 1991 California months' supply peaked at 16.3 and LA at 24.1. In the 1990s SoCal real prices fell 30–40%. |
| "Prices are crashing" | **No** | US real prices are −5.0% from the May 2022 peak (Shiller/Case-Shiller), against −35.7% in 2006–12. Nominal prices are +2.1% YoY (Case-Shiller, Sep 2026). SoCal real median prices are 5–15% below the 2022–24 peak, against 40–61% in the 2006 bust. |

## Why the Redfin gap is at a record while the fundamentals are not

1. **It is a buyer collapse, not a seller flood.** Compared with the Nov 2017–19 average:

   | Market | Active listings ("sellers") | Redfin's buyer estimate |
   |---|---|---|
   | US | −4% | −42% |
   | Los Angeles | −3% | −39% |
   | Orange County | −28% | −40% |
   | San Diego | −21% | −45% |
   | Inland Empire | −14% | −46% |

   Year over year in the US, 83% of the move in the gap came from fewer buyers (`buyers_sellers_decomposition.csv`).
2. **The gap has drifted away from supply metrics.**
   - Regressing the gap on active ÷ pending gives an R² of 0.46–0.50 over 2013–2026.
   - The residual averages +30 pts in 2025 and +40 pts in 2026.
   - A post-2023 intercept shift of +31 pts is significant (HAC p < 1e-9), and CUSUM rejects stability (p < 1e-20).
   - The gap is therefore not a like-for-like measure across eras. Part of the record is a lack of buyers that doesn't show up in inventory, and part may come from Redfin's buyer-estimation method. Redfin revised Nov 2025 from 37.2% to 46.4%.
3. **The lock-in caps supply.**
   - 66% of mortgages still carry rates below 5%, against a market rate of 7.2% (NMDB 2026Q2). The peak was 85% in 2022Q1.
   - Owners who don't need to sell aren't listing.
   - So listings stay at or below 2019 levels even as buyers vanish. That produces slow sales without a glut.
4. **Affordability is the one area where today rivals 2008.**
   - Not one of the four pre-registered dimensions, so it is reported separately.
   - Affordability lens: Riverside −1.21 vs −1.09 in the 2008 window; San Bernardino −1.29 vs −1.10. This is the one lens where today is worse than 2008.
   - Affordability is at its all-time worst in 2023-10 nationally and in every SoCal county.
   - This is what drives the buyer strike.

## Southern California detail

- **Months' supply** (C.A.R. Unsold Inventory Index, STL-adjusted, 3-month average):

  | Area | Today | Worst 2008-window reading |
  |---|---|---|
  | OC | 3.1 | 17.4 |
  | LA | 3.9 | 19.5 |
  | Riverside | 4.3 | 24.8 |
  | SoCal region | 3.7 | 7.7 |

  - The SoCal region series starts in 2008, so its window misses the 2007 peak.
  - OC is the worst since 2020-07; Riverside the worst since 2019-04.
  - **San Bernardino is the exception:** 5.2 months is its highest since 2011-07. It is still far below its 2008-window peak of 24.0.
- **SoCal SAI** (equal weights, 3-month average; 0 = long-run average):

  | County | SAI | Percentile since the 1990s |
  |---|---|---|
  | OC | 0.00 | 39th |
  | San Diego | −0.00 | 40th |
  | LA | −0.18 | 29th |
  | Ventura | −0.16 | 31st |
  | Riverside | −0.44 | 12th |
  | San Bernardino | −0.42 | 13th |

  - 2008 lows were −1.3 to −2.6.
  - The Inland Empire is the soft spot. The coast is near normal on inventory but weak on affordability.
- **CRMLS segments** (current snapshot; closings Jul–Nov 2026; every cell has n ≥ 10):
  - **Luxury above $3M is the weakest pocket.** It has 7.1 months of supply, vs 4.1 under $750K (1.71×, 95% CI 1.62–1.80). It sells at 97.1% of list.
  - **Condo/townhome vs SFR:** 4.4 vs 3.1 months.
  - **Inland Empire vs coast:** 4.5 vs 3.5 months.
  - **Rancho Santa Margarita (92688 + 92679):**
    - 2.6 months of supply, 32% tighter than SoCal overall (CI 0.56–0.83).
    - 55% of actives have taken a price cut, vs 44% across OC, but cuts are shallow (median 2.6%).
    - 92688: 2.2 months, 100.0% of list. 92679: 3.0 months, 98.3% of list.
  - See `output/crmls_segments.md`.

## Outlook 2027–2029 (ESTIMATE; `output/forecast_notes.md`)

| Scenario | Probability | US existing sales, 2027 (NAR basis) | US months' supply, 2027 | 30-yr rate, 2027 avg | US median price, 2028 | SoCal median SFH, 2028 |
|---|---|---|---|---|---|---|
| Base: rates near 7% in 2027, easing to ~6.6% in 2028 | **50%** | 3.68M (80% PI 3.42–4.00M) | 4.5 (4.0–5.3) | 6.95% (6.4–7.7) | $391k ($367–429k) | $890k ($816k–1.04M) |
| Bull: rates ~6.5% in 2027, lock-in eases | **15%** | 3.80M (3.53–4.13M) | 4.4 | 6.56% | $394k | $908k ($833k p10) |
| Bear: job-loss shock (US unemployment ~5.8% in 2028, SoCal ~7.3%) | **35%** | 3.48M (3.24–3.79M) | 4.6 | 7.37% | $380k | $817k ($749k p10) |

*NAR basis = Redfin homes-sold count × 1.148, the 13-month overlap ratio. 80% bands under-cover in backtests (65–76%), so read them as roughly 70% intervals. Probabilities: about half of backtest outcomes moved at least half-way to a Bull/Bear deviation; that share is split by leading indicators (4 bearish, 1 bullish).*

- In the base case the Redfin gap stays around 73% through 2027.
- Base 2027: US sales −6.7% and nominal prices −1.4%; SoCal sales −0.8%, prices −0.4%. That is more bearish than Redfin, NAR and C.A.R. on 10 of 16 comparisons, because late-2026 pendings are down 14% YoY.
- The Bear case takes SoCal medians about 8% below the 2026 average ($886k) by 2028, with an 80% low near −15%. That is a real correction, but a fraction of 2006–12's 40–60% real declines.
- None of the scenarios reaches 2008-style inventory or distress.
- The main risk is the Bear labour shock, which would turn a buyer strike into forced selling.
- **Triggers to watch:**
  - PMMS below 6.5% for 4 weeks by Jun 2027 (Bull).
  - Unemployment at or above 4.6% (3-month average) or a Sahm-rule trigger by Jun 2027 (Bear).
  - Pendings YoY below −10% for 3 months (Bear).
  - New listings YoY above +5% (the "unlock" signal).

## Gaps that limit confidence

- There is no Redfin gap before 2013, so 2008 values are estimates with wide bands.
- NAR existing-home months' supply for 2006–2012 is quoted from press releases and blogs (71 of 84 months). Inventory before Dec 2011 predates NAR's re-benchmark, so 2008-era months' supply is overstated by roughly 14%, which makes the 2008 comparison look worse than it really was. Even a 14% haircut (11.7 → about 10.1) leaves today far below it.
- Pending ÷ active, sale-to-list and price-cut shares do not exist before 2012.
- SoCal distress uses state-level proxies.
- SoCal prices are deflated with US CPI.
- CRMLS history is complete only from Jul 2026.

Full list: `gaps.md`.
