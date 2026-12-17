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
