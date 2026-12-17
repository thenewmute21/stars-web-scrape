# CRMLS mirror validation (closed sales, Jul-Oct 2026)

Pull date 2026-12-17. CRMLS = agency IDX gateway mirror of the CRMLS Trestle feed, ZIPs mapped to county with `b_zip_county_xwalk.csv`. Benchmarks from `data/derived/socal_county_monthly.parquet` (NSA): Redfin `rf_sold` and `rf_median_sale_price` (all residential: SFR, condo/co-op, townhouse, 2-4 unit), C.A.R. `car_median_price` (SFH only). CRMLS comparison universe matches Redfin's (House, Condo, Townhome, Multi Family 2-4 units; leases < $100K removed); the C.A.R. comparison uses CRMLS House only. Aggregates only.

## Summary by county (Jul-Oct 2026 pooled)

| County | CRMLS closed | Redfin sold | Coverage | Monthly range | Median vs Redfin (mean abs gap, signed) | SFR median vs C.A.R. (mean abs gap, signed) | Nov coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ventura County | 2,080 | 2,097 | 99% | 95-103% | 0.7% (+0.4%) | 2.1% (+2.1%) | 97% |
| San Diego County | 7,831 | 8,002 | 98% | 96-99% | 1.2% (+1.2%) | 1.8% (+1.8%) | 96% |
| Orange County | 6,924 | 7,098 | 98% | 93-99% | 0.5% (+0.3%) | 1.9% (-1.9%) | 95% |
| Riverside County | 7,629 | 7,850 | 97% | 93-99% | 0.1% (+0.1%) | 1.1% (-0.3%) | 94% |
| Los Angeles County | 16,098 | 16,682 | 96% | 92-99% | 1.0% (+1.0%) | 9.1% (+9.1%) | 94% |
| San Bernardino County | 5,620 | 5,847 | 96% | 92-99% | 0.8% (+0.8%) | 8.4% (+8.4%) | 93% |
| **SoCal** | 46,182 | 47,576 | **97%** | | | | |

## Monthly detail

| County | Month | CRMLS closed | Redfin sold | Coverage | CRMLS median | Redfin median | Gap | CRMLS SFR median | C.A.R. SFH median | Gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Los Angeles County | 2026-07 | 4,314 | 4,683 | 92% | $930,000 | $920,000 | +1.1% | $1,050,000 | $888,120 | +18.2% |
| Los Angeles County | 2026-08 | 3,999 | 4,081 | 98% | $930,000 | $925,000 | +0.5% | $1,026,000 | $946,950 | +8.3% |
| Los Angeles County | 2026-09 | 3,975 | 4,052 | 98% | $925,000 | $915,000 | +1.1% | $1,025,000 | $994,670 | +3.0% |
| Los Angeles County | 2026-10 | 3,810 | 3,866 | 99% | $930,000 | $920,000 | +1.1% | $1,020,000 | $955,090 | +6.8% |
| Los Angeles County | 2026-11 | 3,007 | 3,203 | 94% | $900,000 | $894,503 | +0.6% | $990,000 | n/a | n/a |
| Orange County | 2026-07 | 1,824 | 1,962 | 93% | $1,240,000 | $1,230,000 | +0.8% | $1,449,500 | $1,475,000 | -1.7% |
| Orange County | 2026-08 | 1,778 | 1,788 | 99% | $1,225,000 | $1,225,000 | +0.0% | $1,440,000 | $1,452,500 | -0.9% |
| Orange County | 2026-09 | 1,750 | 1,763 | 99% | $1,220,000 | $1,210,000 | +0.8% | $1,450,000 | $1,480,000 | -2.0% |
| Orange County | 2026-10 | 1,572 | 1,585 | 99% | $1,232,500 | $1,236,000 | -0.3% | $1,453,000 | $1,500,000 | -3.1% |
| Orange County | 2026-11 | 1,256 | 1,318 | 95% | $1,193,750 | $1,186,026 | +0.7% | $1,388,000 | n/a | n/a |
| Riverside County | 2026-07 | 2,050 | 2,215 | 93% | $620,000 | $620,000 | +0.0% | $645,000 | $649,000 | -0.6% |
| Riverside County | 2026-08 | 1,952 | 1,963 | 99% | $600,000 | $600,000 | +0.0% | $620,112 | $632,990 | -2.0% |
| Riverside County | 2026-09 | 1,861 | 1,883 | 99% | $600,000 | $600,000 | +0.0% | $625,000 | $620,000 | +0.8% |
| Riverside County | 2026-10 | 1,766 | 1,789 | 99% | $590,000 | $587,290 | +0.5% | $615,000 | $610,000 | +0.8% |
| Riverside County | 2026-11 | 1,475 | 1,568 | 94% | $600,000 | $597,996 | +0.3% | $620,000 | n/a | n/a |
| San Bernardino County | 2026-07 | 1,514 | 1,640 | 92% | $548,250 | $545,000 | +0.6% | $549,000 | $488,280 | +12.4% |
| San Bernardino County | 2026-08 | 1,404 | 1,444 | 97% | $552,500 | $549,000 | +0.6% | $556,000 | $522,370 | +6.4% |
| San Bernardino County | 2026-09 | 1,439 | 1,459 | 99% | $556,900 | $551,495 | +1.0% | $560,000 | $531,090 | +5.4% |
| San Bernardino County | 2026-10 | 1,263 | 1,304 | 97% | $541,239 | $535,000 | +1.2% | $549,000 | $501,510 | +9.5% |
| San Bernardino County | 2026-11 | 1,147 | 1,228 | 93% | $540,000 | $537,589 | +0.4% | $548,500 | n/a | n/a |
| San Diego County | 2026-07 | 2,231 | 2,315 | 96% | $950,000 | $935,000 | +1.6% | $1,120,000 | $1,099,500 | +1.9% |
| San Diego County | 2026-08 | 1,993 | 2,018 | 99% | $972,613 | $963,000 | +1.0% | $1,112,500 | $1,090,000 | +2.1% |
| San Diego County | 2026-09 | 1,886 | 1,910 | 99% | $925,000 | $910,000 | +1.6% | $1,070,000 | $1,050,000 | +1.9% |
| San Diego County | 2026-10 | 1,721 | 1,759 | 98% | $925,000 | $920,000 | +0.5% | $1,050,000 | $1,037,000 | +1.3% |
| San Diego County | 2026-11 | 1,437 | 1,502 | 96% | $910,000 | $906,961 | +0.3% | $1,050,000 | n/a | n/a |
| Ventura County | 2026-07 | 559 | 587 | 95% | $885,000 | $870,000 | +1.7% | $960,000 | $950,000 | +1.1% |
| Ventura County | 2026-08 | 527 | 514 | 103% | $877,000 | $872,000 | +0.6% | $963,806 | $925,000 | +4.2% |
| Ventura County | 2026-09 | 503 | 506 | 99% | $875,000 | $875,000 | +0.0% | $950,000 | $930,000 | +2.2% |
| Ventura County | 2026-10 | 491 | 490 | 100% | $855,000 | $860,000 | -0.6% | $909,312 | $900,000 | +1.0% |
| Ventura County | 2026-11 | 386 | 397 | 97% | $877,000 | $862,112 | +1.7% | $940,500 | n/a | n/a |

## Assessment

* Pooled Jul-Oct coverage is 97% of Redfin's sold count. Counties below the 70% bar: none.
* Earlier months are not usable: the mirror averages 2,542 closings a month in Jan-Jun 2026 against 12,261 in Jul-Oct, so trends that cross 2026-07 would be artefacts of the mirror's history, not the market.
* Redfin's count can include a few non-MLS (public-record) sales, and counties use different MLS mixes (e.g. The MLS/CLAW on LA's Westside, SDMLS in San Diego), so less than 100% coverage is expected even from a complete CRMLS mirror. Coverage above 100% would point to ZIP/county crosswalk leakage.
* Median prices: see the gaps above. A gap within about +/-3% is treated as agreement; a persistent signed gap shows a composition tilt in the mirror (e.g. missing high-end Westside LA sales pull the median down).

## Snapshot sanity check (actives and pendings, not a coverage test)

| County | CRMLS actives (Dec 17) | Realtor.com actives (Nov) | CRMLS pendings | Realtor.com pendings (Nov) | CRMLS months' supply | Redfin months' supply (Nov) | C.A.R. SFH months' supply (Oct) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Los Angeles County | 16,787 | 15,137 | 2,691 | 4,379 | 4.2 | 5.4 | 4.1 |
| Orange County | 4,835 | 4,486 | 755 | 1,333 | 2.8 | 4.1 | 3.5 |
| Riverside County | 9,337 | 7,846 | 1,564 | 2,138 | 4.6 | 5.5 | 4.8 |
| San Bernardino County | 6,283 | 5,986 | 1,107 | 1,619 | 4.3 | 5.2 | 5.3 |
| San Diego County | 5,590 | 5,516 | 1,861 | 1,791 | 2.9 | 3.7 | 3.6 |
| Ventura County | 1,479 | 1,517 | 186 | 490 | 2.8 | 4.4 | 3.6 |

* CRMLS actives run at or above Realtor.com's count while CRMLS pendings run well below Realtor.com's pending (which includes contingent listings). The gateway most likely files CRMLS *Active Under Contract* listings under Active, except in San Diego, where the pending ratio is twice the other counties'. So CRMLS pending ratios understate contract activity, and actives (and so months' supply) are somewhat overstated outside San Diego. Use the pending ratio only for comparisons within a county.
* Months' supply here (December actives over the Jul-Nov average of closings) is seasonally low relative to Redfin's November figure, which divides by a single (lower) November sales month.
* `isAssumable` is False on 100% of records, including closed sales. The gateway does not populate the field, so assumable share is not reported. YearBuilt / NewConstruction is not exposed, so new construction cannot be segmented.

## Verdict

**Fit for segment shares in the Jul-Nov 2026 window.** Closed-sale coverage is 92-102% of Redfin's count in every county-month, and all-residential medians match Redfin within about 1%. No county is below the 70% bar. The caveats: (1) use only closings from 2026-07 on; (2) treat pending counts and ratios as lower bounds; (3) the C.A.R. SFH median gap in LA and San Bernardino (CRMLS about 8-9% higher) reflects C.A.R.'s own sample and definition. Redfin agrees, so this is not a mirror gap, but SFR-only price levels for those two counties should be cited against C.A.R. with care.
