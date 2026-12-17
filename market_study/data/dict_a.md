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
