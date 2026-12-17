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
