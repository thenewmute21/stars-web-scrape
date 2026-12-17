# Gaps: prefix `c` (pull date 2026-12-16)

## 1. C.A.R. long history (the most important gap)

- **What is missing:** the historical spreadsheets linked from https://www.car.org/marketdata/data/housingdata. These cover:
  - median prices and county sales % changes (1990s onward)
  - the Unsold Inventory Index and median time on market
  - HAI history (since 1984)
  - the "Full Excel" county tables and the Annual Historical Data Summary (1968 onward)
- **Why:** all of these are now hosted on **carorg.sharepoint.com**, which the sandbox proxy blocks (HTTP 403, "host not allowed"). WebFetch also fails (DNS blocked). The Annual Historical Data Summary page also requires a member login.
- **Fix:** allow `carorg.sharepoint.com`. The share links are listed in `data/raw/car/housingdata_page.html`, `countysalesactivity_page.html` and `haitraditional_page.html`. Appending `&download=1` to a SharePoint share link normally returns the file.
- **Substitute used:** every monthly sales release and quarterly HAI release still on www.car.org. The 2024 and earlier release URLs now return a "not found" page. Coverage is:
  - county/region/state median price, UII and median time on market for **Dec 2023 to Oct 2026**
  - county sales % changes for Dec 2024 to Oct 2026
  - statewide SAAR sales, Dec 2023 to Oct 2026 (with holes)
  - HAI, Q4 2023 to Q3 2026
- **Not available from this substitute:**
  - the 1980-82 and 1990-96 California comparisons from C.A.R. data
  - county sales **levels** (C.A.R. publishes only % changes)
  - the share of listings with price reductions (not in any release)
  - sale-to-list ratio by county (statewide only, in the release text)
- **C.A.R. November 2026 release:** not yet published. Per C.A.R.'s schedule it is due about Dec 17, 2026. The script probes for `November2026sales` on each run, so re-running `code/01c_car.py` will pick it up. The latest release used is October 2026 (released Nov 17, 2026).

## 2. NAR history

- **Historical existing-home sales file:** restricted. NAR's page says "Historical data can be purchased in the REALTOR® Store" (store.realtor). Public PDFs give only 13 months plus 3 annual averages. Coverage:
  - EHS: Nov 2025 to Nov 2026
  - PHSI: Oct 2025 to Oct 2026
  - RCI: Nov 2026, Oct 2026 and Nov 2025 only
- **Pre-2025 history:** NAR series are also in FRED, but FRED carries only the latest 13 months under NAR's licence. Another stream (prefix `a`) handles FRED.
- **RCI distressed share for 2008-2012:** not retrieved. The only primary-source statement is Yun's quote in the Nov 2026 EHS release: "...when inventory reached 4 million homes and more than a third of sales were distressed" (no specific month given).
- **Pending Home Sales for November 2026:** not yet released (due late Dec 2026).

## 3. Distress

### ATTOM

- **Latest monthly report on the site:** August 2026 (released Sep 17, 2026). The September, October and November 2026 monthly reports were not on attomdata.com (checked the category pages and RSS feed on 2026-12-16).
- **California:** there is no complete annual or monthly California series. California counts appear only when ATTOM names CA among the top states. ATTOM's state tables are licensed data.
- **Distressed sales share:** quoted for 2015 and 2016 only. ATTOM's 2008-2012 shares were not found on allowlisted pages.

### Cotality / CoreLogic

- **Q3 2026 Homeowner Equity report:** not found on cotality.com. The latest is Q2 2026, with 2.1% underwater.
- **California negative equity share:** not given in the 2025-2026 releases.
- **2009-2011 history:** only the national peak is quoted ("26% of mortgaged properties in Q4 2009"). Old CoreLogic releases with California peaks are not on cotality.com, and corelogic.com is not allowlisted.

### MBA National Delinquency Survey

- **Blocked:** www.mba.org returns a Cloudflare JavaScript challenge (HTTP 403) to scripted requests. Nothing was retrieved: no Q3 2026 foreclosure inventory %, no foreclosure starts %, and no 2009-2010 peaks.
- **Leads only:** web-search summaries are in `data/clean/c_distress_search_leads_UNVERIFIED.csv`. These figures are not verbatim and not data.
  - Q3 2026 total delinquency 4.42% SA (as relayed from a secondary article).
  - Q3 2026 seriously delinquent 2.12%.
  - Q4 2025 foreclosure starts 0.20%.

### DataQuick / CoreLogic SoCal history (item 5)

- **Not retrieved:** dqnews.com and calculatedriskblog.com are not allowlisted.
- **Leads only (unverified search summaries):** SoCal foreclosure resales peaked at 56.7% of resales in February 2009. California Q1 2009 was 58.1%.
- **No verified figure** for the "SoCal 2007-08 sales lowest since 1988" claim.

## 4. Forecasts

### Blocked primary documents (leads only)

The forecasts below could not be retrieved from primary documents. Leads, which are web-search summaries and not verbatim, are in `data/clean/c_consensus_forecasts_search_leads_UNVERIFIED.csv`.

- **Fannie Mae ESR:** www.fanniemae.com serves a Cloudflare challenge (403) for the forecast page and the `media/document/pdf/housing-forecast-MMYYYY` files.
  - A search summary says the Dec 9, 2026 forecast puts 2027 existing-home sales at 3.855M and the 30-year rate at 7.2% in 2027.
  - Another summary gives 7.5% for the rate. This is unresolved.
- **MBA Mortgage Finance Forecast:** blocked (Cloudflare).
- **Realtor.com 2027 forecast:** www.realtor.com is not allowlisted. The econdata S3 bucket holds no forecast.
- **Zillow annual outlook (Dec 3, 2026):** the press PDF is on s25.q4cdn.com (not allowlisted), and zillow.com/research returns a PerimeterX block. Substitute: Zillow's own ZHVF data file from files.zillowstatic.com (US and SoCal metros, Nov 2026 to Nov 2027). It is in the main forecast file.
- **UCLA Anderson Forecast (Dec 2026):** anderson.ucla.edu is not allowlisted. No housing figures were found even in search summaries.

### Gaps within retrieved forecasts

- **NAR 2027:** "flat" sales and prices and a 6.8% rate (retrieved). NAR did not publish a housing starts number.
- **Redfin:** no housing starts forecast.
- **C.A.R.:** a California forecast only.

## 5. Data-quality notes

- **C.A.R.:** values revised in later releases overwrite earlier ones (the latest release wins). Example: Oct 2025 SAAR was 282,590 in the Oct 2025 release and 282,760 in the Oct 2026 release.
- **NAR:** releases come from the simulated 2026 calendar. The November 2026 EHS was released Dec 9, 2026, and the December 2026 EHS is due Jan 12, 2027.
