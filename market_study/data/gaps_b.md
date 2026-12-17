# Gaps: prefix `b` (listing-market trackers), pull of 2026-12-16

This file lists what was requested but not obtained, or obtained only with caveats. The lines this script logs automatically are in `data/raw/_logs/b_gaps_*.txt`.

## Redfin "% more sellers than buyers" (Balance of Power)

**Verified, not a gap.** The full monthly national series was downloaded from Redfin's own Data Center file:
- Source: `redfin_data_center/buyers_and_sellers/monthly/country.csv`
- Coverage: 167 months, 2013-01 to 2026-11, seasonally adjusted
- Clean file: `b_redfin_buyers_sellers`, series `rf_bs_seller_buyer_pct_difference`

Current-vintage values (file last updated 2026-12-03):

| Month | Value |
|---|---|
| Nov 2026 | 72.61 |
| Oct 2026 | 69.54 |
| Nov 2025 | 46.36 |

Redfin's article states the same figures verbatim: https://www.redfin.com/news/buyers-vs-sellers-november-2026/, "There were an estimated 72.6% more home sellers than buyers in November … The margin is up from 69.5% a month earlier and 46.4% a year earlier."

Caveats:
- **There is no pre-2013 history.** Redfin publishes no 2006–2012 values, so a 2008 comparison on this metric cannot be made from Redfin data. Redfin's own wording is qualitative only, e.g. "since the housing market crashed after the 2008 financial crisis" (Sep 2026 article) and "Redfin economists estimate that the last time we saw a stronger buyer's market was in the years following the 2008 financial crisis" (Oct 2025 article). These are not numbers.
- **The series is heavily revised.** The Nov 2025 article published 37.2% for Nov 2025; the current vintage is 46.4%. December 2025 has been published as 47.1, 45, 45.2, 48.9, 49.5, 50.1 and 51.8% in successive articles. The modelled buyer counts were also re-levelled: the Nov 2025 article had about 1.43M buyers, while the current file has 1.03M for Nov 2025. Every quoted vintage is kept in `data/raw/redfin/quoted_figures.csv`. Only the data-file series is internally consistent.
- **Metro coverage.** Metro buyers/sellers data exists only for Redfin's top-50 metros from 2016-01: LA, Anaheim (Orange County), Riverside and San Diego. **Oxnard/Ventura is not covered** and there is no substitute. There are no county, city or ZIP buyers/sellers figures.
- **Census regions** (including West) were downloaded to raw only (`buyers_and_sellers/monthly/all_census_regions.csv`). They are not in the clean files because "census_region" is not a conventions geo level.
- **Datawrapper chart CSVs** are blocked by the sandbox proxy (`datawrapper.dwcdn.net`, 403; tried once). The substitute is the Data Center CSV above, which holds the full series.

## Redfin trackers

- The legacy `redfin_market_tracker/*.tsv000.gz` files return AccessDenied. **Substitute:** the new Data Center CSVs under `https://redfin-public-data.s3.us-west-2.amazonaws.com/redfin_data_center/` (paths listed in `index.json`). They were found in the JS of https://www.redfin.com/news/data-center/downloads/.
- **City and ZIP data are rolling 3-month windows**, not calendar months (series suffix `_roll3m`). Monthly city/ZIP figures are not published.
- **Weekly data** (rolling 4-week windows) starts in 2019-04 in the files, even though the page JS says 2016. Weekly data covers nation and metros only. There is no weekly county, city or ZIP data.
- The **Redfin HPI** metro file has no Oxnard. It ends 2026-10, because the November RHPI is due on 2026-12-22.
- **Contract cancellations, delistings and property-type files** were pulled for nation, CA, metros and counties only. City and ZIP versions exist (0.5–4 GB each) but were not pulled.
- **Ambiguous city names.** Four Redfin city names match a SoCal place but also exist elsewhere in California:
  - Burbank
  - Green Valley
  - Rolling Hills
  - Spring Valley

  Redfin's city file has no county field, so both region IDs were kept, labelled "[redfin_id=…]". The downstream user must choose the correct one, e.g. by comparing levels with the Zillow city series. None of the priority OC cities is affected.
- All priority places are present as Redfin cities: Rancho Santa Margarita, Mission Viejo, Irvine, Lake Forest, Laguna Niguel, Ladera Ranch, San Clemente, Dana Point, Laguna Hills, Aliso Viejo and Coto de Caza. ZIPs 92688 and 92679 are present.
- Redfin **median DOM is not CDOM**. It resets on relisting, per Redfin's definition. No CDOM is published.
- **Redfin "sellers" ≠ Realtor.com active listings ≠ Zillow inventory.** Do not splice them.

## Realtor.com

- **Hotness Country and State History files return 403** (AccessDenied) from the S3 bucket. There is no substitute. Hotness is available for metro, county and ZIP only, from 2017-08.
- Core metrics start 2016-07, so there is **no 2008 coverage**.
- The definitions page (realtor.com/research/data) is blocked from the sandbox. Definitions in `dict_b.md` come from FRED's notes and a third-party copy of the data dictionary, and are flagged there as such.
- Nation and state rows have 15 series, versus 26 at metro, county and ZIP, because there is no Hotness file at those levels.

## Zillow

- The `zillow.com/research/data/` page returns 403 (PerimeterX bot wall). File names were resolved by requesting the known `files.zillowstatic.com/research/public_csvs/<dir>/<Geo>_<stem>.csv` patterns directly, and all requested files returned 200. Methodology pages could not be re-read, so the definitions in `dict_b.md` are not re-verified.
- Listing and sales metrics are published only at **metro (MSA) and US level**:
  - for-sale inventory
  - new listings
  - newly pending
  - sales count nowcast
  - days to pending
  - price cuts
  - sale-to-list
  - share sold above list
  - median sale/list price
  - market heat index
  - new construction

  There are no county, city or ZIP versions, and no substitute (Redfin county/ZIP and Realtor.com county/ZIP data cover those levels).
- Listing metrics start 2018-01. Sales count nowcast and raw median sale price start 2008-02, which is the only Zillow listing-market data that reaches the 2008 window. ZHVI starts 2000 (smoothed) or 1996 (raw).
- New-construction mean and median price are missing for one of the four SoCal metros in the source file.
- Zillow's "Los Angeles, CA" metro is the full LA-Long Beach-Anaheim MSA (LA + Orange counties). No Anaheim/Orange split exists in Zillow's metro files; use the county or ZIP ZHVI instead.

## Not attempted (out of scope for this agent)

- Pre-2013 sellers/buyers proxy inputs (NAR, Census, C.A.R.). Those belong to the other pull agents and the lead's proxy step.
- No seasonal adjustment and no splicing were done, per the conventions.
