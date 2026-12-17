# Gaps and checks: prefix `e` (C.A.R. historical spreadsheets)

Run 2026-12-17. Script `code/01e_pull_car_history.py`.

## Access
carorg.sharepoint.com share links download fine with a cookie session. The first 302 sets an anonymous `FedAuth` guest cookie. Without that cookie the redirect chain falls through to login.microsoftonline.com, which looks like a block. All 20 linked files downloaded with HTTP 200: the 4 historical xlsx, the county snapshot xlsx plus 6 PDFs, the Monthly Housing Market Outlook (pptx and pdf), the release schedule pdf, the 2 HAI xlsx, the HAI pptx and pdf, and the Oct 2026 forecast pptx and pdf.

## Requested but not obtained
- **Median price back to 1968:** not in any linked file. The earliest monthly median is Jan 1990 for CA and all counties; SoCal starts Jan 1995. No substitute.
- **County HAI since 1984:** county HAI starts Jan 1991 (monthly to 2005, then quarterly). The 1984 to 2015 annual HAI exists for **California and the US only** (from the HAI deck). No SoCal-region HAI series exists; the Q3 2026 snapshot has only the LA Metro, Inland Empire and SF Bay regions.
- **County sales levels:** C.A.R. publishes county sales only as MoM/YoY % changes (1990+). SAAR sales levels are statewide only: 1979-01 to 2026-10 (1979 to 1999 from the Oct 2026 forecast deck's chart cache, 2000+ from the Monthly Housing Market Outlook chart workbook).
- **County sale-to-list ratio, $/sq ft, condo by county:** only Oct 2026, Sep 2026 and Oct 2025 (snapshot workbook). Statewide sale-to-list ratio and $/sq ft are monthly from Jan 2007. The 1990+ history of these series is not published.
- **Price-reduction history:** statewide only (share of listings reduced, median reduction), Jan 2010 to Oct 2026. Nothing by county.
- **UII / time on market before 1990:** CA only, from Jan 1988 (deck workbook). Counties start in 1990 or later: UII for Orange and San Diego from 1992, Riverside from 1997, San Bernardino from 1998, and SoCal UII from 2008.
- **Condo median price, UII and time on market:** statewide monthly from 1990. County and region values exist only for the 3 snapshot months.
- **C.A.R. November 2026 release:** NOT out at check time (2026-12-17, about 00:10 UTC). The release URL (`.../2026releases/November2026sales`) returned C.A.R.'s 404 page, and the newsreleases index's newest sales release is October 2026. The C.A.R. schedule PDF (revised 12/15/2026) lists "Dec. 17: November Existing Home Sales". Nothing was added to quoted_figures.csv. Re-check later on Dec 17.

## Internal choices
- The deck's regional UII sheet (Bay Area / SoCal / Central Valley, 2009+) was **dropped**. It disagrees with the historical UII workbook in about half the months (max 2.4 months), and the workbook covers those regions.
- Overlaps are resolved by priority: historical workbook, then the Outlook and HAI deck workbooks, then the forecast chart cache, then the snapshot. The deck CA UII differs from the workbook in 48 of 442 overlapping months (max 0.6 months, mostly 2009 to 2011; ±0.1 later). The deck CA DOM differs in 18 months (max 8.2 days, in Jan 2018). Only the deck's 1988 to 1989 values (absent from the workbook) are used, so these are spliced onto the workbook series.
- The Oct-2026 forecast cache SAAR matches the Outlook series except at 8 points from 2025 on (older vintage). It is used only for 1979 to 1999, which is a vintage splice inside one C.A.R. series.
- The historical HAI workbook (unrounded) vs the HAI deck quarterly (rounded to whole %): the deck differs by up to 1.8 pts in 2015 to 2016. The workbook was used.

## Overlap check vs `c_` (release-parsed, Dec 2023 to Oct 2026)
Full table: `data/raw/_logs/e_overlap_vs_c.csv`. Matched on series, geo, date, freq and sa. "Priority geos" = CA, SoCal, LA, Orange, San Diego, Riverside, San Bernardino, Ventura.

| series | n matched | exact | max abs diff (all geos) | max abs diff (priority geos) |
|---|---|---|---|---|
| car_median_price_sfh | 2134 | 2112 | 88,000 USD (Lassen Aug-26) | 3,140 USD (SoCal Feb-25) |
| car_median_price_condo (CA) | 35 | 35 | 0 | 0 |
| car_unsold_inventory_index_sfh | 2133 | 2121 | 2.2 mo (Shasta Dec-23) | 0.2 mo |
| car_unsold_inventory_index_condo (CA) | 35 | 35 | 0 | 0 |
| car_median_time_on_market_sfh | 2132 | 2125 | 15.5 d (Tehama Aug-26) | 1.5 d |
| car_median_time_on_market_condo (CA) | 35 | 35 | 0 | 0 |
| car_sales_saar_sfh (CA) | 34 | 21 | 22,650 (Dec-23: e 246,590 vs c 223,940) | same |
| car_sales_pct_chg_mom_sfh | 1402 | 125 | 118.8 pts (Lassen) | 10.7 pts (Riverside Mar-26) |
| car_sales_pct_chg_yoy_sfh | 1402 | 122 | 87.5 pts (Tehama) | 8.2 pts (Riverside Mar-26) |
| car_sale_to_list_ratio_sfh (CA) | 30 | 17 | 1.87 pts (Feb-25: e 99.87 vs c 98.0) | same |
| car_median_price_per_sqft_sfh (CA) | 30 | 23 | 5 USD (May-25: 438 vs 443) | same |
| car_hai_sfh (Q) | 648 | 0 | 9.8 pts (Yuba Q4-25) | 5.4 pts (Riverside Q4-25) |
| car_hai_median_price / PITI / min income (Q3-26) | 57 each | all | 0 | 0 |

Reading the table:
- (a) Levels (prices, UII, DOM) agree exactly in more than 99% of cases. The few differences are C.A.R. revisions of the latest 1 to 2 months or of small counties.
- (b) Many `c_` % changes and HAI values are rounded as printed in the releases (1 decimal; whole %). That explains the median absolute differences of 0.03 pts for % changes and 0.33 pts for HAI. The large % change and HAI differences come from C.A.R. revising history after first publication: the e files are the current revised history.
- (c) CA SAAR: C.A.R. has since revised Dec 2023 from 223,940 (as quoted in the Dec 2024 release) to 246,590. Both current C.A.R. files (Outlook deck and forecast deck) show 246,590, so YoY rates computed on the release-text levels in `c_` are not comparable with the e history. 2025 to 2026 values differ by up to about 5,000 because of seasonal-factor revisions.
- (d) The Feb 2025 sale-to-list value in `c_` (98.0) is a **parse error in c**. The Feb 2025 release (data/raw/car/releases/2025/feb2025sales.html) says "99.9 percent in February 2025", and the e value is 99.87.

**Recommendation:** for time-series work, use `e_car_history` (one consistent, current vintage). Use `c_` only for figures as first published.
