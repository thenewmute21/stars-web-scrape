# Gaps: prefix `f` (NAR national history 1999-2012, pull date 2026-12-17)

Script: `code/01f_nar_history.py`. Output: `data/clean/f_nar_history.{parquet,csv}`.
Quoted figures: `data/raw/nar_history/quoted_figures.csv` (226 rows). Staging file: `data/raw/nar_history/websearch/extracts.csv`.
Revision choices: `data/raw/nar_history/websearch/conflicts_resolved.csv` (14 cases).

## 0. Why the history is patchy (access)

| Source | Status |
|---|---|
| NAR historical EHS file | Paid only ("Historical data can be purchased in the REALTOR® Store"). The nar.realtor sitemap (10,590 URLs, saved in `raw/nar_history/sitemap/`) has no 2006-2012 releases. The only 2011 file found was the Sept-2011 RCI PDF (used). Other `reports/2011/realtors-confidence-index-2011-MM.pdf` names return 404. |
| FRED / ALFRED | Rolling 13 months only. Checked `fredgraph.csv?id=HOSSUPUSM673N&vintage_date=2014-01-01`: it returns 2025-11..2026-11. GitHub copies of the FRED NAR series are also 13-month windows. |
| **HUD USHMC PDFs (www.huduser.gov)** | **Blocked.** Every URL (index pages and PDFs such as `/portal/periodicals/ushmc/fall10/nat_data.pdf`) returns HTTP 202 with an empty body, a bot challenge. This happens with the convention UA and with WebFetch. A browser UA was not tried: auto-mode denied it as challenge circumvention. |
| Calculated Risk, CNNMoney, HousingWire, RISMedia, CNBC, NMP, MortgageNewsDaily | Not on the sandbox allowlist (DNS refused; WebFetch also refused). web.archive.org and Common Crawl are blocked too. Figures were taken from **WebSearch** results instead. |
| Reuters / NYT | WebSearch refuses these domains. |

**Fix:** allow `www.huduser.gov` without the challenge, or allow `www.calculatedriskblog.com`. Then the USHMC "Historical Data" tables and the CR monthly posts could be downloaded and parsed, replacing every search extract below.

## 1. Caveat on the WebSearch figures (read before use)

- `quote_type = page_title`: the verbatim HTML title of the outlet page, as listed by the search tool (e.g. "Calculated Risk: September Existing Home Sales: 4.53 million SAAR, 10.7 months of supply"). Highest reliability.
- `quote_type = search_extract`: text the search tool returned for the result set. It is mostly sentences quoted from the page (often NAR release wording), but it **could not be checked against the page byte-for-byte**.
  - When the query was limited to one domain, the outlet is certain. The specific post URL is the best match from the result list.
  - In a few rows the page could not be identified. Their URL is a label or archive page and the quote says so (e.g. 2009-04 and 2009-06 distressed share).
- Do not treat these as primary data. Spot-check the peaks (below) against a primary source once HUD or NAR access exists.

## 2. Coverage obtained (monthly points, 2006-01..2012-12 unless noted)

| Series | Points | Missing |
|---|---|---|
| `nar_months_supply` (total, NAR definition) | 71 of 84 | 2006-01, 02, 03, 08, 11; 2007-04, 07, 08, 12; 2008-08; 2009-05, 11; 2012-03 |
| `nar_inventory` (total, NSA) | 40 of 84 | 44 months, mostly 2010-04..2011-11 and 2012 |
| `nar_sales_saar` | 168 (1999-01..2012-12, complete) | none |
| `nar_sales_annual` | 9 years: 2002, 2003, 2005, 2007-2012 | 1999, 2000, 2001, 2004, 2006 |
| `nar_median_price` | monthly: 7 points (peak 2006-07, trough candidate 2012-01, others); annual: 2007, 2008, 2009 | annual 1999-2006 and 2010-2012; a full monthly series |
| `nar_distressed_share` (2009-2012) | 29 of 48, plus 2008-11 and the 2009 annual figure | 2009-01, 02, 03, 05, 07, 11, 12; 2010-01, 04, 05, 06, 11; 2011-01, 10, 11, 12; 2012-10, 11, 12 |
| `nar_median_dom` | 5 points (2011-08, 2012-01, 07, 08, 12) | everything else. NAR's EHS release did not carry DOM before ~2011, and the RCI published only DOM *distributions* (e.g. the Sept-2011 RCI chart). |

`nar_sales_annual` notes:
- 2007-2010 are the Dec-2011 benchmark-revised values.
- 2010 = 4.19M is from NAR's own 3-6-12 document. The Lawler/CR table gives 4.182M.

Supplementary (not NAR's headline measure, do not splice): `nar_sf_months_supply_frbsa` and `nar_sf_sales_saar_frb`, 53 months each, 2005-10..2010-02, complete. They come from FRB Greenbook Part 2 table "Private Housing Activity" (35 PDFs on www.federalreserve.gov). They are:
- **single-family** existing homes (NAR data)
- months' supply = **SA** inventory / SA sales (Board staff seasonal adjustment)
- later Greenbook vintages override earlier ones.

After 2010-04 the Tealbook no longer prints this table.

## 3. Vintage / revision issues

- **Benchmark revision of 21 Dec 2011.**
  - What changed: NAR cut 2007-2010 sales and inventory levels by about 14% (CR: "sales and inventory were downwardly revised by 14.3 percent").
  - What did not: per NAR as quoted by CR, there was "no change to relative month's supply".
  - Consequences:
    - `nar_sales_saar` (Trading Economics snapshot, LastUpdate 2013-10..2015-04) is **post-benchmark**. It matches NAR's current statement that July 2010 = 3.45 million.
    - **`nar_inventory` values before Dec 2011 are pre-benchmark first prints** (or revisions within a few months). They are about 14% higher than NAR's current history. No post-benchmark monthly inventory was found.
    - `nar_months_supply` is comparable across the revision.
    - The Greenbook SF sales are pre-benchmark.
- **Within-year revisions:** when a later release restated a month, the later value was kept (14 cases, listed in `conflicts_resolved.csv`), e.g.:
  - 2008-07 inventory: 4.67M (first print) became 4.57M
  - 2011-10 months' supply: 8.0 became 7.7
  - 2011-12 months' supply: 6.2 became 6.4
- **July 2010 months' supply:** 12.5 is the first print, cited again in later 2010 posts. One search summary mentioned "a cyclical peak of 12.1 months in July 2010" from a 2012 CR post, but no page could be tied to it, so it was not used. If NAR's current history shows 12.1, the first print was revised.
- **Median price:**
  - 2006-07 peak: $230,400 (later vintage, HousingWire 2015). The first print was $230,000.
  - 2012-01: $154,700. CNN called it "lowest since November 2001". It is the lowest monthly value found, but it is not confirmed as the series trough because no full monthly series was found.
- **2010 annual median price:** only a preliminary $172,700 (from a forecast release). It is kept in quoted_figures as `median_price_annual_prelim` and excluded from the tidy file.

## 4. Peaks found

- **Months' supply 2008 peak:** 11.2 months (2008-04, 2008-07 and 2008-11, all first prints). 2008-06 was 11.1.
- **All-time peak in this window:** 12.5 months in 2010-07, then 12.0 in 2010-08.
- **SF Greenbook measure** (SA inventory) peaks at 10.74 in 2008-01.
- **Inventory peak:** 4.57M in 2008-07 (revised, pre-benchmark). An earlier record was 4.431M in 2007-05.
- **Sales SAAR:** peak 7.25M in 2005-09; trough 3.45M in 2010-07 (post-benchmark vintage).
- **Distressed share:** highest monthly values found are 45% (2008-11, "about 45%" per Yun; and 2009-04). In 2011 the share was 40% in 2011-03, then fell to 22% by 2012-08.
