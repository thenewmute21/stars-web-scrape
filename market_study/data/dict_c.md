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
