# Data dictionary

Tidy long format for every file in data/clean: `date, freq, geo_level, geo, source, series, value, units, sa, vintage`.

Prefixes: a_ = national/official (FRED, Census, FHFA, Fed, NY Fed, Freddie Mac); b_ = trackers (Redfin, Realtor.com, Zillow); c_ = C.A.R./NAR/ATTOM/consensus; 
e_ = C.A.R. long history (SharePoint workbooks); f_ = NAR 1999–2012 published figures; g_ = Shiller; d_ = CRMLS listing-level (local only, never committed).

## Derived files (data/derived)

| File | Contents |
|---|---|
| national_monthly.parquet | Wide monthly US panel 1960–2026 (see panel_manifest.csv for each column's source series) |
| socal_county_monthly.parquet | Long: date, geo (6 counties, CA, SoCal region), metric, value |
| backcast_gap_*.csv | Proxy backcasts of Redfin gap; columns mean, lo80, hi80, lo95, hi95; ESTIMATES |
| scorecard_national.csv / scorecard_socal.csv | Pre-registered metric comparisons: today 3-mo vs worst 2008-window 3-mo; percentile (100 = worst for sellers in series history); worst-since |
| scorecard_verdicts.json | Dimension results, weights, verdict, falsification clause |
| sai_national.parquet | Lens z-scores (supply_demand, speed_liquidity, pricing, affordability, lens_distress) and SAI (equal, PCA, rank, with distress), 1991+; higher = better for sellers |
| sai_national_extended_2012.parquet | Same with Redfin components, z-scored on 2012–2026 only |
| sai_socal.parquet | County SAI (C.A.R. components), 1992+ (Riverside 1997+, San Bernardino 1998+) |
| event_study*.csv | Metrics aligned at real-price peaks (month 0) |
| downturn_comparison.csv | Extremes per episode: 1980–82, 1990–96, 2006–12, 2022–26 |
| buyers_sellers_decomposition.csv | Log decomposition of Redfin gap change into sellers vs buyers |
| leading_indicators.csv | Best lead correlation and Granger p-values |
| source_reconciliation.csv | Latest values of the same concept across sources |
| robustness_2008_windows.csv | 2008 comparison under alternative window definitions |
| lockin_distribution.csv | NMDB outstanding-mortgage rate buckets, quarterly |
| forecast_scenarios.csv | Scenario, probability, metric, year, p10/p50/p90 |
| forecast_backtest.csv / forecast_consensus_compare.csv | Rolling-origin backtest errors / comparison with published forecasts |
| crmls_*.csv | CRMLS aggregates (n≥10 per cell): segments, ZIP metrics, effects with CIs, validation vs Redfin/C.A.R. |


---
<!-- from dict_a.md -->

# Data dictionary — agent a (national macro/housing + California/SoCal official series)

Produced by `code/01a_pull_national.py`. All outputs are tidy long format (`date, freq, geo_level, geo, source, series, value, units, sa, vintage`); see `data/sources_log_a.csv` for per-series coverage, URL and raw file.

General conventions used in these files:
* `date` = first day of the period (month start, quarter start, Jan 1 for annual); weekly = the source's week date (PMMS: Thursday release date).
* Weekly series are stored natively (`freq=W`) **and** as a calendar-month average (`freq=M`, series suffix `_m`). Daily FRED series (if pulled) are stored only as monthly averages (`_m`).
* `geo_level="region"` is used for Census regions/divisions (West Census Region, Pacific Census Division); it is not in the shared list but is needed for these tables. The West region and Pacific division contain California and are context only.
* Nothing is seasonally adjusted, spliced or deflated here. Where a source publishes both SA and NSA, both are kept (`sa` column, `_sa` series suffix).

| Output file | Contents |
|---|---|
| `a_census.parquet` | Census New Residential Sales (NRS), New Residential Construction (NRC), Housing Vacancy Survey (HVS) |
| `a_fhfa.parquet` | FHFA HPI (US, Pacific division, CA, 5 SoCal CBSAs/MDs; SoCal counties annual), FHFA NMDB outstanding-mortgage and performance statistics (US, CA) |
| `a_fhfa_zip_annual.parquet` | FHFA developmental annual ZIP5 HPI, ZIPs with prefix 900–930 |
| `a_nyfed_hhdc.parquet` | NY Fed Household Debt & Credit report (2026Q3 workbook) |
| `a_freddiemac_pmms.parquet` | Freddie Mac PMMS full weekly history |
| `a_fed_board.parquet` | Federal Reserve Board DDP: H.15 rates, bank delinquency rates (CHGDEL), household debt service ratios (FOR) |
| `a_fred.parquet` | 73 FRED series (CSV bytes retrieved via the WebFetch tool because the sandbox proxy to FRED failed — see gaps_a.md) |

## Census — New Residential Sales (new single-family houses)
Methodology: https://www.census.gov/construction/nrs/methodology.html ; definitions: https://www.census.gov/construction/nrs/definitions/index.html ; historical tables: https://www.census.gov/construction/nrs/data/series.html
* **Sold (`census_nrs_sold`, `_saar`)**: a house is counted as sold when a sales contract is signed or a deposit accepted (contract-based, i.e. closer to "pending" than to closings; cancellations are netted out in later revisions). NSA = count in the month (thousands); SA = seasonally adjusted annual rate. Includes houses at all stages (not started / under construction / completed).
* **For sale (`census_nrs_for_sale`, `_sa`)**: houses for sale at end of period (thousands), all stages, incl. not-yet-started units with permits. `_completed` = completed (“standing”) inventory — the part most comparable to existing-home listings.
* **Months' supply (`census_nrs_months_supply`, `_sa`)**: houses for sale at end of period ÷ houses sold in the period (at the current sales rate). Note: NSA months' supply uses NSA monthly sales, SA uses SAAR/12.
* **Median months for sale (`census_nrs_median_months_for_sale`)**: median number of months since *completion* for completed houses sold in the period (from 1975). Not a DOM measure for the full inventory.
* **Median/average price (`census_nrs_median_price`, `_average_price`, quarterly `_q`)**: of new houses sold, nominal dollars, NSA; quarterly Table Q6 is the source of FRED MSPUS/ASPUS.
* By stage of construction: `census_nrs_{sold|for_sale}_{not_started|under_construction|completed}[_sa]`.

## Census — New Residential Construction
https://www.census.gov/construction/nrc/definitions/index.html — **Starts**: excavation begun for footings/foundation. **Permits**: units authorized in permit-issuing places. Totals and 1-unit structures; SA series are annual rates (thousands, SAAR), NSA are monthly counts (thousands).

## Census — Housing Vacancies and Homeownership (CPS/HVS)
https://www.census.gov/housing/hvs/definitions.pdf — **Homeowner vacancy rate**: vacant-for-sale-only units ÷ (owner-occupied + vacant for sale only + vacant sold not yet occupied) ×100. **Rental vacancy rate**: vacant for rent ÷ (renter-occupied + vacant for rent + rented not occupied) ×100. **Homeownership rate**: owner-occupied ÷ occupied units ×100. Quarterly, survey-based (sampling error ~0.2–0.3 pp for US rates; margins of error in HVS tables B-1..B-10). 2025Q4 is based on Nov–Dec 2025 only (Oct 2025 not collected). Revisions/controls changed in 1980, 2002 (2000 census) and later — see table footnotes.

## FHFA House Price Index
https://www.fhfa.gov/data/hpi ; technical description: https://www.fhfa.gov/document/d/hpi/hpi_specifications.xlsx and the HPI dictionary saved in `data/raw/fhfa/hpi_dictionary.xlsx`.
* Repeat-sales indexes on single-family properties with conforming mortgages acquired/guaranteed by Fannie Mae/Freddie Mac (excludes jumbo, cash and most FHA/VA in the traditional indexes).
* `fhfa_hpi_po` = **purchase-only** (sales pairs only; monthly for US and divisions, quarterly for states/metros; base 1991 = 100). `_sa` = FHFA's seasonally adjusted version.
* `fhfa_hpi_at` = **all-transactions** (adds refinance appraisals; quarterly; base 1980Q1 = 100 for US/states, 1995Q1 = 100 for metros); longest history (1975+), NSA only. Appraisal content makes it smoother and slower at turning points.
* `fhfa_hpi_exp` = **expanded-data** purchase-only index (adds county recorder data and FHA loans; from 1991).
* `fhfa_hpi_po_distress_free` = purchase-only index excluding REO and short sales (available for the largest metros).
* `fhfa_hpi_at_county_annual`, `fhfa_hpi_at_zip5_annual` = developmental annual all-transactions indexes (base 2000 = 100) and `_chg` = annual % change, last updated 2026-03-31 (through 2025). ZIP panel covers ZIP prefixes 900–930 (the six SoCal counties plus a few neighbouring areas); no ZIP→county crosswalk applied.
* MSAD = Metropolitan Division (LA–Long Beach–Glendale = LA County; Anaheim–Santa Ana–Irvine = Orange County).

## FHFA National Mortgage Database (NMDB) aggregate statistics
https://www.fhfa.gov/data/nmdb ; data dictionary/technical notes: `data/raw/fhfa/nmdb-aggregate-statistics-data-dictionary-technical-notes-2026q1.pdf`.
* 5% sample of closed-end first-lien residential mortgages in the credit-bureau file (each sample loan = 20 loans). Market = "All Mortgages". Quarter = status at end of quarter (date stored as quarter start).
* `VALUE1` (no suffix) = loan-count weighted; `_upbw` suffix = `VALUE2`, weighted by unpaid principal balance.
* **Outstanding (`nmdb_out_*`, 2013Q1+)**: `pct_intrate_lt_3`, `_3_4`, `_4_5`, `_5_6`, `_ge_6` = share of active mortgages by *contract rate at origination* (<3%, 3.00–3.99, 4.00–4.99, 5.00–5.99, ≥6%) — the rate lock-in distribution. `ave_intrate` average contract rate. `pct_mtmltv_*` = share by mark-to-market LTV (current UPB ÷ (origination value × HPI growth)); `pct_mtmltv_gt100` = negative equity share. Also tenure (`pct_tenure_*`, years since origination), loan age, VantageScore distribution, market shares (government/enterprise/other), totals (`tot_loans` thousands, `tot_upb` and `tot_loanamt` $bn), average monthly payment.
* **Performance (`nmdb_perf_*`, 2002Q1+)**: `p3089dl` = % of active loans 30–89 days past due; `p90dl` = % 90+ days past due; `pforecl` = % in foreclosure, bankruptcy or deed-in-lieu; `pforb` = % in forbearance (2019Q4+). Count-weighted only.

## NY Fed Household Debt and Credit (CCP/Equifax)
https://www.newyorkfed.org/microeconomics/hhdc ; data dictionary: https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/data_dictionary_HHDC.pdf (saved in raw/nyfed if retrievable).
* 5% random sample of individuals with a credit report (Equifax). Quarterly from 2003Q1 (credit-score distribution from 1999Q2). Not seasonally adjusted.
* `nyfed_new_foreclosures` = number of consumers (thousands) with a **new foreclosure notation** on their credit report in the quarter (a foreclosure *start/completion notation*, not a count of properties). `nyfed_new_bankruptcies` likewise.
* `nyfed_pct_bal_90plus_mortgage` = % of mortgage balance 90+ days delinquent (stock); `_heloc`, `_all` similarly. State versions (`*_state`) come from the state charts (CA and the "ALL" national row).
* `nyfed_pct_consumers_new_foreclosure_state` = % of consumers with a credit report who had a new foreclosure notation in the quarter.
* `nyfed_mort_orig_score_*` = mortgage origination volume ($bn, quarterly, incl. refinances) by Equifax Riskscore 3.0 band; `_median`, `_p25`, `_p10` = credit-score distribution of originations.
* `nyfed_mort_trans_current_to_*` = % of current mortgage balances transitioning to 30–60 / 90+ days late in the quarter.

## Freddie Mac Primary Mortgage Market Survey (PMMS)
https://www.freddiemac.com/pmms (about: https://www.freddiemac.com/pmms/about-pmms). Weekly average contract rates for conforming, conventional first-lien purchase mortgages for borrowers with ~20% down and strong credit; `_points` = average fees and points (% of loan). 30y from 1971-04, 15y from 1991-08, 5/1 ARM 2005–2022-11. Same data FRED republishes as MORTGAGE30US/15US/5US.

## Federal Reserve Board (Data Download Program)
* H.15 (https://www.federalreserve.gov/releases/h15/): `frb_fed_funds_effective` (monthly average of daily effective rate), `frb_treasury_10y`, `frb_treasury_2y` (constant-maturity yields, monthly averages).
* Charge-off and delinquency rates (https://www.federalreserve.gov/releases/chargeoff/about.htm): `frb_delinq_resid_re_*` = delinquent (30+ days past due incl. nonaccrual) residential real-estate loans booked in domestic offices ÷ end-of-period loans, all commercial banks (`all_banks`) or 100 largest; quarterly, SA and NSA. This is the source FRED uses for DRSFRMACBS/DRSFRMT100S.
* Household debt service ratios (https://www.federalreserve.gov/releases/housedebt/about.htm): required principal+interest payments ÷ disposable personal income; total, mortgage and consumer. DDP package ends 2024Q1 (old vintage); FRED `fred_mdsp`/`fred_tdsp` are a revised vintage starting 2005Q1 at a different level — do not splice.

## FRED (when available)
Each FRED series is stored with `source="FRED"` and the FRED ID in `sources_log_a.csv`/description; definitions follow the originating agency (BLS for CPI/unemployment/payrolls, S&P CoreLogic Case-Shiller for `fred_cs_*` — repeat-sales, 3-month moving average, Jan 2000 = 100; NAR for `fred_nar_*`; Realtor.com for `fred_rdc_*`). See https://fred.stlouisfed.org/series/<ID> for each.

FRED-specific notes: `fred_nhsusspt` = new houses **sold** by sales price, total (NSA, 2020+), not inventory; `fred_nhfsepucs` = new houses for sale **under construction** (SA). `fred_nar_*` carry only the latest 13 months (NAR licensing). `fred_cpi_metro` LA = LA-Riverside-Orange CMSA (discontinued 2017-12); San Diego monthly = 1965-1986 bimonthly/monthly, `fred_cpi_metro_annual` = San Diego-Carlsbad annual 1984-2025. `fred_usrec` = NBER-based recession indicator (1 = recession month). `fred_dgs10_m`, `fred_t10y2y_m` = monthly averages of daily data.


---
<!-- from dict_b.md -->

# Data dictionary — prefix `b` (listing-market trackers)

Script: `code/01b_pull_trackers.py`. Pull date (vintage): 2026-12-16.
All clean files are in long format: `date, freq, geo_level, geo, source, series, value, units, sa, vintage`.
Sources are kept separate. Nothing is spliced, and nothing is seasonally adjusted by us. `sa` reports what the source published.

## Clean files

| File | Contents |
|---|---|
| `data/clean/b_realtor.parquet/.csv` | Realtor.com Core and Hotness inventory metrics. Nation, California, 4 SoCal CBSAs, 6 SoCal counties, SoCal ZIPs. Monthly, NSA. |
| `data/clean/b_redfin_buyers_sellers.parquet/.csv` | Redfin "Balance of Power: Buyers & Sellers". Nation from 2013-01, Redfin top-50 SoCal metros from 2016-01. Monthly, SA. |
| `data/clean/b_redfin_tracker.parquet/.csv` | Redfin Housing Market Tracker (monthly), Price Drops, Contract Cancellations, Delistings/Relistings, Property Types and Redfin HPI. Nation, CA, SoCal metros, 6 counties. |
| `data/clean/b_redfin_tracker_cityzip.parquet/.csv` | Redfin Housing Market Tracker and Price Drops for SoCal cities and ZIPs. These are **rolling 3-month windows** (series suffix `_roll3m`). |
| `data/clean/b_redfin_weekly.parquet/.csv` | Redfin weekly tracker (rolling 4-week windows, suffix `_4wk`): nation and SoCal metros. `date` = window end date. |
| `data/clean/b_zillow.parquet/.csv` | Zillow ZHVI tiers and types (state, metro, county, city), metro market metrics, ZORI, new construction. |
| `data/clean/b_zillow_zip.parquet/.csv` | Zillow ZHVI tiers and types plus ZORI for SoCal ZIPs. |
| `data/clean/b_zip_county_xwalk.csv` | ZIP → county / city / metro for the 6 SoCal counties, taken from the Zillow ZIP ZHVI file. Used for ZIP filtering. |
| `data/raw/redfin/quoted_figures.csv` | Redfin's published sellers-vs-buyers figures, quoted verbatim from articles with URLs (conventions schema). |

## Geography notes (do not mix across sources without care)

- **Realtor.com metros** are 2023 OMB CBSAs: 31080 Los Angeles-Long Beach-Anaheim (LA + Orange counties), 40140 Riverside-San Bernardino-Ontario, 41740 San Diego-Chula Vista-Carlsbad, 37100 Oxnard-Thousand Oaks-Ventura.
- **Redfin metros** use OMB *metropolitan divisions* where they exist. Per Redfin's crosswalk (`data/raw/redfin/metro_county_mapping_all.csv`):
  - "Los Angeles, CA metro area" = Los Angeles County
  - "Anaheim, CA metro area" = Orange County
  - "Riverside, CA metro area" = Riverside + San Bernardino
  - "San Diego, CA metro area" = San Diego County
  - "Oxnard, CA metro area" = Ventura County

  RHPI metro names omit " metro area".
- **Zillow metros** are MSAs named by principal city: "Los Angeles, CA" (LA-Long Beach-Anaheim, i.e. LA + Orange), "Riverside, CA", "San Diego, CA", "Oxnard, CA". Nation = "United States".
- Counties use the form "Orange County, CA" in all three sources. ZIPs are 5-character strings. Cities are "Name, CA". Redfin cities with a duplicate name get "[redfin_id=…]" appended, and Zillow cities with a duplicate name get "[County]" appended.
- **ZIP filter.** A ZIP is in scope if Zillow assigns it to one of the 6 counties, or if Redfin assigns it to one of the 5 SoCal Redfin metros. Redfin ZIPs are filtered by Redfin's own `METRO` column.
- **City filter.** Redfin city names are matched against Zillow's list of places in the 6 counties (304 places). This includes CDPs such as Ladera Ranch and Coto de Caza where the sources publish them.

## Realtor.com (series prefix `rdc_` = Core, `rdc_hot_` = Hotness)

Source: https://www.realtor.com/research/data/. That page is blocked from the sandbox. Files come from `econdata.s3-us-west-2.amazonaws.com/Reports/{Core,Hotness}/`.

Definitions below follow Realtor.com's data-library wording as reproduced on FRED and in a third-party copy of the data dictionary. The realtor.com page itself could not be opened to re-verify them.

| Series | Definition | Units |
|---|---|---|
| `rdc_active_listing_count` | Count of active for-sale listings in the month, excluding pending listings where a pending status exists. | count |
| `rdc_pending_listing_count` | Count of pending listings in the month, where a pending definition is available for the geography. | count |
| `rdc_total_listing_count` | Active + pending listings. | count |
| `rdc_pending_ratio` | Pending listing count ÷ active listing count. | ratio |
| `rdc_new_listing_count` | Listings newly added in the month. | count |
| `rdc_median_days_on_market` | Median days that listings in the month have been on the market (listing-age based; it is not days-to-contract). | days |
| `rdc_price_reduced_count`, `rdc_price_reduced_share` | Listings with a price cut in the month, as a count and as a share of active listings (0–1). | count / share |
| `rdc_price_increased_count`, `rdc_price_increased_share` | Listings with a price increase in the month, as a count and as a share. | count / share |
| `rdc_median_listing_price`, `rdc_average_listing_price`, `rdc_median_listing_price_per_square_foot`, `rdc_median_square_feet` | Asking prices and sizes of the listing stock. | USD / sqft |
| `rdc_quality_flag` | Realtor.com data-quality flag. The exact definition could not be retrieved from the sandbox, so treat a non-zero value as "use with caution". | flag |
| `rdc_hot_hotness_score` | Composite of the supply score and demand score, equally weighted (per FRED's description). Supply score = the area's median-DOM ranking against other areas of the same type. Demand score = based on realtor.com listing page views. | 0–100 |
| `rdc_hot_hotness_rank`, `rdc_hot_hh_rank` | Rank by hotness score, and rank by household count. | rank |
| `rdc_hot_median_dom_vs_us`, `rdc_hot_page_view_count_per_property_vs_us`, `rdc_hot_median_listing_price_vs_us` | The area's value relative to the US value. | days diff / ratio |

Caveats:
- Coverage starts 2016-07.
- Realtor.com revised its inventory methodology in late 2021 and again in October 2022. Every release restates the full history, so this vintage is internally consistent but is not comparable to older downloads.
- `_mm` and `_yy` change columns were dropped because they can be recomputed.

## Redfin (series prefix `rf_`)

Methodology: https://www.redfin.com/news/data-center/methodology/ (saved to `data/raw/redfin/pages/`).
Definitions: https://www.redfin.com/news/data-center-metrics-definitions/ (saved).
Files come from `redfin-public-data.s3.us-west-2.amazonaws.com/redfin_data_center/…`, listed in `index.json`.

**Series naming:** `rf[_dataset][_ptype]_<metric>[_roll3m|_4wk]`. The `sa` column comes from the file's `IS SEASONALLY ADJUSTED` flag or from the column name (NSA/SA).

Datasets:
- `rf_` = housing market tracker
- `rf_pd_` = price drops
- `rf_cc_` = contract cancellations
- `rf_dl_` = delistings/relistings
- `rf_pt_<sfr|condo|townhouse|mf2to4>_` = property types
- `rf_rhpi_` = Redfin Home Price Index
- `rf_bs_[sfr|condo|townhouse_]` = buyers and sellers

Monthly tracker metrics are published both SA and NSA, except median sale price, which is NSA only. Redfin uses X-13ARIMA-SEATS for monthly series and BSTS for weekly new listings, pending sales, active listings and new-listing price. Other weekly metrics are NSA.

Time windows:
- **Nation, state, metro, county:** calendar months.
- **City and ZIP:** rolling 3-month windows (`_roll3m`). `date` is the first day of the window's last month.
- **Weekly:** rolling 28-day windows (`_4wk`). `date` is the window end.

Revisions: history is revised continuously. The latest month is pre-adjusted for expected late-arriving records, during a curing window of about 4 weeks.

Definitions (quoted or paraphrased from the Redfin definitions page):

| Metric (series stem) | Definition |
|---|---|
| `active_listings` | Total listings active at any point during the period. |
| `inventory` | Active listings on the last day of the period. |
| `new_listings` | Homes listed for sale during the period. |
| `pending_sales` | Homes that went under contract during the period. Excludes homes on the market more than 90 days. |
| `homes_sold` | Closed sales. |
| `months_of_supply` | Inventory ÷ home sales. |
| `median_days_on_market` | Median days from listing to going under contract, for homes that went under contract in the period. Excludes homes on the market more than 1 year. Relisted homes reset DOM, so this is not CDOM. |
| `age_of_inventory` | Median days on market of active listings. |
| `average_sale_to_list_ratio` | Average of sale price ÷ final list price. Excludes sales ±50% from list. |
| `average_sale_to_original_list_ratio` | Average of sale price ÷ original list price. |
| `share_sold_above_list` / `share_sold_above_original_list` | % of sales above final / original list price. |
| `percent_off_market_in_two_weeks` (and `_one_week`) | % of homes that went under contract within 2 weeks (1 week) of listing. |
| `pd_percent_active_with_price_drops` | % of for-sale homes whose price was cut below the original ask (monthly). The weekly file averages the weekly shares over 4 weeks. |
| `pd_average_size_of_price_drop` | Average size of the price drop. |
| `pd_percent_homes_sold_with_price_drops` | % of sales that had a price drop. |
| `cc_home_purchase_cancellations`, `cc_percent_of_pending_sales` | Accepted-offer contracts cancelled in the month, as a count and as % of pending sales. |
| `dl_total_delistings`, `dl_share_of_listings_delisted`, `dl_total_relistings`, `dl_share_of_listings_relisted` | Unsold listings removed from the market, and listings relisted. |
| `rhpi_redfin_home_price_index` | Redfin repeat-sales home price index. |

### Balance of Power: Buyers & Sellers (`rf_bs_*`)

Source: `buyers_and_sellers/monthly/{country,top_50_metros,all_census_regions}.csv`.
- National series: 2013-01 onward. Metro series: 2016-01 onward.
- Top-50 metros only. Oxnard is not among them.
- All figures are seasonally adjusted and subject to revision.

Series:
- `rf_bs_sellers` = Redfin estimate of active listings from MLS data, i.e. homes listed for sale over the period.
- `rf_bs_buyers` = modelled number of buyers.
- `rf_bs_seller_buyer_pct_difference` = (Sellers ÷ Buyers − 1) × 100. This is the "% more sellers than buyers" headline figure.
- `rf_bs_buyer_seller_ratio` = Buyers ÷ Sellers.

Classification: buyer's market if the gap is > +10%, seller's market if < −10%, balanced otherwise. The categorical `BALANCE OF POWER` column is kept only in the raw file.

Methodology (quoted from https://www.redfin.com/news/data-center/methodology/):
- "There is no equivalent public data source for the number of active buyers. As such, we use a model to estimate the number of active buyers by combining publicly available MLS data with Redfin's proprietary data on how long buyers spend searching for a home in each metro area."
- "We measure the time from a buyer's first home tour to closing … We use a standard statistical model (an exponential distribution) to convert median buyer search time into a monthly buyer match rate."
- "Number of Buyers = (Seller Match Rate ÷ Buyer Match Rate) × Number of Sellers"

Every monthly article repeats the same method: "We estimated the number of buyers using proprietary Redfin data on the typical time from a buyer's first tour to close of purchase, and MLS data on active listings and pending sales. The estimated number of sellers in the market is simply the number of active listings in the MLS. These estimates are seasonally adjusted and subject to revision."

Redfin says the national long-run average number of buyers and sellers is roughly equal. The series has **no pre-2013 history**.

Published article figures differ from the current data file because of revisions. For example, December 2025 was reported as 47.1%, 45%, 45.2%, 48.9%, 49.5%, 50.1% and 51.8% across successive articles. November 2025 was first published as 37.2% and is now 46.4%. Treat `quoted_figures.csv` as a record of past vintages, not as a series.

## Zillow (series prefix `zillow_`)

Source pages: https://www.zillow.com/research/data/ and https://www.zillow.com/research/methodology-neural-zhvi-32128/. Both are blocked from the sandbox by a PerimeterX 403, so these definitions could not be re-read during this pull. Files were taken directly from `files.zillowstatic.com/research/public_csvs/<dir>/<Geo>_<stem>.csv`, and the exact stem is in `sources_log_b.csv`. Source dates are month-end; we converted them to month-start.

Suffixes:
- `_sm` = 3-month smoothed. Zillow's metric files are smoothed, not seasonally adjusted, so they are tagged NSA.
- `_sm_sa` = smoothed and seasonally adjusted (SA).
- `_raw` = unsmoothed, NSA.

| Series | Definition (Zillow Research wording as generally documented; not re-verified this pull) |
|---|---|
| `zillow_zhvi_all_mid_sm_sa` | Zillow Home Value Index, all homes (SFR + condo/co-op), mid tier: file tier 0.33–0.67, i.e. homes in the 33rd–67th value percentiles. Smoothed, SA. Headline ZHVI. |
| `zillow_zhvi_all_mid_raw` | Same as above, but raw (not smoothed, not SA). |
| `zillow_zhvi_all_bottom_sm_sa` / `_top_sm_sa` | Bottom tier (file tier 0.0–0.33) and top tier (file tier 0.67–1.0) ZHVI. |
| `zillow_zhvi_sfr_sm_sa` / `zillow_zhvi_condo_sm_sa` | ZHVI for single-family homes, and for condo/co-op. |
| `zillow_for_sale_inventory_*` | Count of unique listings active at any time in the month. |
| `zillow_new_listings_*` | Listings first shown in the month. |
| `zillow_newly_pending_*` | Listings that changed to pending in the month. |
| `zillow_sales_count_nowcast` | Estimated count of sales transactions in the month, nowcast from incomplete public records. |
| `zillow_median_days_to_pending_*` / `zillow_mean_days_to_pending_sm` | Days from first listing to pending status, for listings that went pending in the month. |
| `zillow_share_listings_price_cut_*` | Share of the month's listings with at least one price cut (0–1). |
| `zillow_mean_sale_to_list_*` | Mean ratio of sale price to final list price (ratio). |
| `zillow_share_sold_above_list_*` | Share of sales above final list price (0–1). |
| `zillow_median_sale_price_*` | Median sale price. |
| `zillow_median_list_price_sm` | Median list price. |
| `zillow_market_heat_index` | Zillow Market Heat Index. Higher = hotter, i.e. more favourable to sellers. |
| `zillow_newcon_sales_count_raw`, `zillow_newcon_median_sale_price`, `zillow_newcon_mean_sale_price` | New-construction sales count and price. |
| `zillow_zori_sm` / `zillow_zori_sm_sa` | Zillow Observed Rent Index (all homes plus multifamily), smoothed, and smoothed + SA. |

Coverage:
- ZHVI from 2000-03 (smoothed, as published for these geographies) or 1996-02 (raw).
- Listing metrics from 2018-01.
- Sales count and median sale price (raw) from 2008-02.
- ZORI from 2015-01.
- Listing and sales metrics exist only at Zillow metro (MSA) and national level. There is no county, city or ZIP version.


---
<!-- from dict_c.md -->

# Data dictionary: prefix `c` (C.A.R., NAR, ATTOM, Cotality, forecasts)

Pull date 2026-12-16. All tidy files use the long format in `code/CONVENTIONS.md`. Series names carry a source prefix (`car_`, `nar_`, `attom_`).

## C.A.R. (California Association of REALTORS®). Files: `c_car_monthly`, `c_car_hai_quarterly`

Methodology notes are printed in each release (e.g. https://www.car.org/news-events/mediacenter/newsreleases/2026releases/October2026sales). The HAI methodology is at https://www.car.org/marketdata/data/haimethodology.

- **Coverage:** existing **single-family detached** homes only (`_sfh`). Condo/townhome series (`_condo`) are statewide only. The data come from a survey of more than 90 REALTOR® associations and MLSs, covering roughly 90% of the market. C.A.R. revises the sample and history over time. Each value in our files is the one from the latest release that printed it.
- **`car_median_price_*`:** median sold price, NSA. C.A.R. warns that the median reflects the mix of homes sold and is not a constant-quality price.
- **`car_sales_saar_sfh`:** statewide closed-escrow sales at a seasonally adjusted annualized rate, taken from the release text. County sales appear only as percent changes:
  - `car_sales_pct_chg_mom_*` is month over month.
  - `car_sales_pct_chg_yoy_*` is year over year.
  - The statewide row is SA. County and region rows are NSA.
- **`car_unsold_inventory_index_*` (UII):** months needed to sell the current inventory at the current sales rate. It is C.A.R.'s months' supply measure.
- **`car_median_time_on_market_*`:** median days to sell, i.e. the median number of days a home that sold was on the market. Whether relists are reset (DOM) or cumulated (CDOM) is not stated.
- **`car_sale_to_list_ratio_sfh`:** statewide only, from the release text. It is the final sale price divided by the **original** list price, as a percent.
- **`car_median_price_per_sqft_sfh`:** statewide only, from the release text.
- **Regions:** "Southern California", "Los Angeles Metro Area" (5 counties: Los Angeles, Orange, Riverside, San Bernardino, Ventura) and "Inland Empire" (Riverside and San Bernardino) are C.A.R.'s own aggregates. They are stored with `geo_level=metro` and the suffix "(C.A.R. region)". They are not Census CBSAs.
- **HAI (`car_hai_*`):** the percent of households able to afford the median-priced home. It assumes a 20% down payment, the effective composite 30-year rate, and PITI no more than 30% of income. The release also gives the median price, monthly PITI and minimum qualifying income for the quarter (`car_hai_median_price_*`, `car_hai_monthly_payment_piti_*`, `car_hai_min_qualifying_income_*`). Dates are quarter-start.
- **Price reductions:** C.A.R. did not publish a share of listings with price reductions in any release retrieved.

## NAR (National Association of REALTORS®). Files: `c_nar_monthly`, `c_nar_annual`, `c_nar_metro_quarterly`

Methodology: https://www.nar.realtor/research-and-statistics/housing-statistics/existing-home-sales/methodology

- **Existing-home sales (`nar_sales_saar`, `nar_sales_nsa`):**
  - These are closed transactions of single-family homes, condos and co-ops.
  - Sales are shown both as a SAAR and as NSA monthly counts.
  - Geographies are the US and the 4 Census regions.
  - The prefix `nar_sf_` marks single-family only and `nar_condo_` marks condo/co-op.
- **Inventory (`nar_inventory`):** homes for sale at month end, NSA. The annual rows are December values.
- **Months' supply:**
  - `nar_months_supply` (from the overview tables) is NSA inventory divided by the SAAR sales pace.
  - `nar_sf_months_supply_sa` comes from the supplemental PDF and is SA inventory divided by SA sales.
- **Median price (`nar_median_price`):** NSA.
- **PHSI (`nar_pending_home_sales_index_sa`/`_nsa`):** an index of signed contracts, with 2001 = 100.
- **REALTORS® Confidence Index (`nar_rci_*`):** a monthly survey of REALTORS® about their most recent sale.
  - **Median DOM:** "data estimated based on RCI monthly survey and MLS data".
  - **Distressed share:** foreclosures and short sales as a percent of sales.
  - The survey also gives first-time buyer, cash and above-list shares.
  - Only the current month, the prior month and the same month a year earlier are public.
  - RCI report: https://www.nar.realtor/research-and-statistics/research-reports/realtors-confidence-index
- **Metro prices (`nar_metro_median_price_sf`):** median single-family price by CBSA (NAR prints it in $000s; we convert it to USD). The Q3 2026 file is preliminary ("p").

## ATTOM. Files: `c_attom_annual`, `c_attom_monthly`, `data/raw/attom/quoted_figures.csv`

Methodology is printed in each report (e.g. https://www.attomdata.com/news/market-trends/foreclosures/august-2026-foreclosure-market-report/).

- **`attom_properties_with_foreclosure_filings`:** the count of **properties** with at least one foreclosure filing in the period: a default notice (NOD/LIS), an auction notice (NTS/NFS) or a bank repossession (REO). In annual reports a property is counted once, under its most recent filing. A repeat filing of the same document type within the state's estimated foreclosure timeline is not re-counted.
- **`attom_foreclosure_rate_pct_housing_units`:** annual filings as a percent of all housing units. For monthly reports, `attom_housing_units_per_foreclosure_filing` is the "1 in N housing units" rate.
- **`attom_foreclosure_starts`:** properties entering the foreclosure process: default notices, or scheduled auctions in states where the auction is the first notice.
- **`attom_reo_completed_foreclosures`:** completed foreclosures, i.e. bank repossessions.
- **Annual filings and rate for 2005-2025** are the printed data labels of ATTOM's chart "U.S. Historical Foreclosure Activity and Rates" (Year-End 2025 report). They match the year-end report texts exactly for all 10 years checked (2016-2025).
- **Distressed sales share (ATTOM home sales reports):** bank-owned sales, short sales and third-party foreclosure-auction sales as a percent of single-family and condo sales. Only 2015 and 2016 are quoted.

## Cotality (formerly CoreLogic). Values in `data/raw/cotality/quoted_figures.csv` only

- **Negative equity share:** mortgaged residential properties whose mortgage debt outstanding is greater than the estimated current value, as a percent of all mortgaged properties. About 5% of the population is not covered. Methodology is in each Homeowner Equity release.
- **Loan Performance Insights:**
  - Delinquency stages: 30+ days (including foreclosure), early (30-59 days), adverse (60-89 days), and serious (90+ days including foreclosure).
  - Foreclosure inventory rate: the share of mortgages in some stage of foreclosure.
  - Rates are measured against homes with mortgages only.

## Forecasts: `c_consensus_forecasts`

- Columns: `org, publish_date, url, metric, period, value, units, geography, verbatim_quote`.
- `value` is numeric. "Flat" or "unchanged" in the source is stored as 0.0, and the verbatim quote shows the original wording.
- Fed SEP values are FOMC participants' **medians**. GDP and PCE are Q4/Q4, unemployment is the Q4 average, and the fed funds rate is the year-end midpoint.
- Zillow ZHVF rows are the forecast % change in the Zillow Home Value Index (smoothed, seasonally adjusted, mid-tier) from the base month 2026-11-30 to each horizon date.
- `c_consensus_forecasts_search_leads_UNVERIFIED.csv` and `c_distress_search_leads_UNVERIFIED.csv` hold web-search summaries, not retrieved documents. They are not data.


---
<!-- from dict_e.md -->

# Data dictionary: prefix `e` (C.A.R. historical spreadsheets)

Pull date 2026-12-17 (vintage column = run date). Script: `code/01e_pull_car_history.py`. Output: `data/clean/e_car_history.parquet` (+ `.csv`), long format per `code/CONVENTIONS.md`, `source="CAR"`.
Raw files: `data/raw/car/history/` (20 files, from the carorg.sharepoint.com share links on the saved C.A.R. pages; `_manifest.json` maps each share link to its file).
Series names and geo labels match `c_car_monthly` / `c_car_hai_quarterly`, so the two can be stacked or compared.

Methodology pages: https://www.car.org/marketdata/data/housingdata (monthly sales and price statistics), https://www.car.org/marketdata/data/countysalesactivity, https://www.car.org/marketdata/data/haimethodology (HAI).

## Sources inside the files (and which wins on overlap)
1. **Historical workbooks** (win on any overlap): MedianPrices / MedianTimeonMarket / UnsoldInventoryIndex / PercentChangeofSales ...ExistingDetachedHomesHistoricalData.xlsx (monthly, Jan 1990 to Oct 2026, 54 counties + CA + C.A.R. regions + a statewide "Condo" column); Historical Housing Affordability Index.xlsx (monthly 1991 to 2005, quarterly 2006Q1 to 2026Q3).
2. **Chart workbooks embedded in C.A.R. decks**: Monthly Housing Market Outlook.pptx (October 2026 edition) and Traditional HAI Presentation.pptx (Q3 2026). These are the data behind C.A.R.'s own charts, read from the `ppt/embeddings/*.xlsx` inside the downloaded pptx. They supply statewide SAAR sales (2000+), sale-to-list ratio and $/sq ft (2007+), price reductions (2010+), share sold above asking, pending sales and active listings, CA UII and time on market for 1988 to 1989, and the CA and US annual HAI for 1984 to 2015.
3. **Chart cache in 2026-10-07 REimagine Forecast.pptx** (chart "California Existing SFR Home Sales"): statewide SAAR for Jan 1979 to Aug 2026. Used only where 1 and 2 have no value, i.e. 1979 to 1999.
4. **Current-month snapshot workbooks**: County Sales & Price Statistics (Public).xlsx (Oct 2026, Sep 2026 and Oct 2025 by county and region, SFH and condo) and Traditional HAI (without pmt & income sheets).xlsx (Q3 2026, Q2 2026 and Q3 2025). They supply the county-level sale-to-list ratio, $/sq ft and condo series, which exist only for these 3 months.

The cross-file checks are in `data/raw/_logs/e_internal_consistency.csv`. Where the same point appears in two files, the snapshot and historical workbooks agree exactly. The decks differ in places, because they are older vintages or rounded.

## Definitions (as C.A.R. uses them)
- **Universe:** existing single-family **detached** homes (`_sfh`) and existing condos/townhomes (`_condo`). C.A.R. surveys more than 90 local REALTOR® associations and MLSs (about 90% of transactions). History is revised: the historical workbooks hold C.A.R.'s *current* revised history, while `c_` holds values as first printed in releases.
- `car_median_price_sfh` / `_condo` (USD, NSA): median sold (closed-escrow) price. It is not quality-adjusted, so it moves with the mix of homes sold.
- `car_median_time_on_market_sfh` / `_condo` (days, NSA): median days on market of homes sold in the month. Header note: OC was refined to avoid double counting, with history revised back to 1999 only.
- `car_unsold_inventory_index_sfh` / `_condo` (months, NSA): UII = the number of months it would take to sell the current supply of homes on the market at the current rate of sales (C.A.R.'s months' supply; the exact formula, e.g. the day-count adjustment, is not printed in the workbook). The workbook notes many local revisions (LA history to 1990, OC refined from Jan 2011, Riverside from 1997, San Bernardino from 1998, Sacramento switching to total actives in Aug 2007, and several North Bay counties reporting only "new" listings Apr 2004 to Aug 2007).
- `car_sales_saar_sfh` (units, SAAR, SA): statewide closed sales of existing SFH, seasonally adjusted and annualized. Statewide only; C.A.R. publishes no county sales levels.
- `car_sales_pct_chg_mom_sfh`, `car_sales_pct_chg_yoy_sfh` (percent): month-over-month and year-over-year % change in closed sales. The California row is computed on the SAAR (`sa=SA`); counties and regions use raw counts (`sa=NSA`). Stored as percent (x100 of the workbook fraction), same as `c_`.
- `car_sales_pct_chg_*_condo`: statewide condo sales % change (MoM from May 2014, YoY from Apr 2015), plus Oct 2026 by county from the snapshot.
- `car_hai_sfh` (percent of households, NSA): Traditional HAI = share of households whose income is at least the minimum needed to buy the median-priced existing SFH. It assumes 20% down, the effective composite 30-yr rate, and PITI no more than 30% of income. freq M for 1991 to 2005 and Q for 2006Q1+ (quarter-start dates), all counties; freq A for 1984 to 2015 (CA and United States only, annual values from the HAI deck). C.A.R. labels the combined Mariposa/Tuolumne column `Mariposa/Tuolumne Counties, CA (C.A.R. combined)`.
- `car_hai_median_price_*`, `car_hai_monthly_payment_piti_*`, `car_hai_min_qualifying_income_*` (USD): HAI inputs for Q3 2026 only.
- `car_sale_to_list_ratio_sfh` / `_condo` (percent): median of sold price / list price (deck: "Sales to List Ratio of Existing Single-Family Homes"). CA monthly from 2007; counties and regions for 3 months only. The `c_` dictionary describes the release-text version as relative to the *original* list price; the workbook does not say which list price it uses.
- `car_median_price_per_sqft_sfh` / `_condo` (USD per sq ft): median price per square foot of living area.
- `car_share_sold_above_asking_sfh` (percent of sales): share of closed SFH sales with sold price above asking price, CA, 2017+.
- `car_share_listings_price_reduced_sfh` (percent of active listings) and `car_median_price_reduction_pct_sfh` (percent of list price): deck slide "Reduced-price listings": the share of SFH listings with a reduced price, and the median reduction amount. CA, 2010+.
- `car_active_listings_sfh` (listings, NSA): statewide active listings of existing SFH, 2018+.
- `car_pending_sales_sfh` / `_condo` (units, NSA) and `car_pending_sales_pct_chg_yoy_*`: statewide pending (under-contract) sales, 2017+. Recent values are fractional, which suggests C.A.R. estimates or scales them.
- **Regions (`geo_level=metro`)**: C.A.R. aggregates, not CBSAs. "Southern California (C.A.R. region)" (SoCal column), "Los Angeles Metro Area (C.A.R. 5-county)" (LA, OC, Riverside, San Bernardino, Ventura), "Inland Empire" (Riverside + San Bernardino), "San Francisco Bay Area" (9 counties), Central Coast, Central Valley, Far North.


---
<!-- from dict_f.md -->

# Definitions: prefix `f` (NAR national history)

NAR methodology: https://www.nar.realtor/research-and-statistics/housing-statistics/existing-home-sales/methodology

| series | definition |
|---|---|
| `nar_sales_saar` | Existing-home sales (single-family, townhomes, condos, co-ops), counted at closing, seasonally adjusted annual rate. Units are homes. NAR re-benchmarked 2007-2010 in Dec 2011, and this file is the post-benchmark vintage. |
| `nar_sales_annual` | Calendar-year existing-home sales total. 2007-2010 are benchmark-revised values. |
| `nar_inventory` | Total existing homes listed for sale at the end of the month, NSA. Values before Dec 2011 are pre-benchmark. |
| `nar_months_supply` | NAR months' supply = NSA inventory ÷ (SAAR sales/12). Calculated Risk describes it as "months-of-supply = (inventory (NSA) / sales (SAAR)) * 12 months". It is seasonal, typically peaking in summer. |
| `nar_median_price` | Median sales price of existing homes, all housing types, NSA, USD. Annual rows give the calendar-year median. |
| `nar_distressed_share` | Foreclosures plus short sales as a % of sales. From NAR's REALTORS® Confidence Index survey of members, reported in the EHS release from late 2008. |
| `nar_median_dom` | Median days on market for homes sold in the month (RCI), as reported in EHS releases from about 2011. |
| `nar_sf_sales_saar_frb` | Existing single-family home sales, SAAR (NAR), as tabled in FRB Greenbook Part 2 "Private Housing Activity". |
| `nar_sf_months_supply_frbsa` | FRB staff months' supply for existing single-family homes: "the ratio of seasonally adjusted inventories to seasonally adjusted sales" (Greenbook footnote). It differs from NAR's NSA-inventory measure. |
