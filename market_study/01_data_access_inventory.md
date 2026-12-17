# Data-access inventory (run 2026-12-16, before design was finalised)

| Source | Access from research sandbox | Depth | Notes / decision |
|---|---|---|---|
| FRED (fredgraph.csv, no key) | ✅ after network allowlist update (slow, ~20–60 s per series) | Mortgage rates from 1971; housing starts from 1959; Case-Shiller from 1987; latest weekly PMMS 2026-12-10 | Primary for macro, rates, Case-Shiller, CPI |
| Census (NRS, HVS) | ✅ | New-home months' supply and for-sale inventory from 1963 | Longest *continuous* supply/demand series, so it is the anchor for the backcast |
| FHFA (HPI, NMDB) | ✅ | HPI from 1975/1991; NMDB rate buckets from ~2013 | Rate lock-in distribution |
| NY Fed CCP | ✅ | New foreclosures from 1999/2003 | Distress dimension |
| Realtor.com research S3 | ✅ | 2016-07 → 2026-11 (country, state, metro, county, ZIP) | Active, new, pending, DOM, price-reduced share |
| Redfin Data Center | ⚠️ page reachable; the legacy S3 bucket returns *AccessDenied* | 2012 → | The agent is hunting for current links. "Sellers vs buyers" figures must come from Redfin articles |
| Zillow Research | ✅ | ZHVI from 2000; inventory/sales metrics from 2018 | County/ZIP prices and segments |
| C.A.R. | ✅ | Median price by county from 1990 (or earlier); Unsold Inventory Index | SoCal long history |
| NAR | ✅ site reachable; historical data restricted | ~3 years public; FRED carries ~1 year | Long history is likely a gap, so substitute Census new-home supply and C.A.R. |
| ATTOM / Cotality / MBA | ✅ press releases only | Point figures | Distress figures are quoted verbatim, not modelled |
| Shiller (Yale) | ❌ econ.yale.edu connection reset; trying shillerdata.com | 1890 → | Optional |
| **CRMLS via Trestle** | ❌ **Not usable in this study** | Per the agency's own notes, an IDX Plus WebAPI feed (sold history from ~2012) | (1) The OAuth client secret is stored in the agent's macOS Keychain, not reachable from this sandbox. (2) An **IDX** licence permits listing *display*; using it to compute and publish market statistics needs written confirmation from CRMLS. (3) Sold history from 2012 cannot cover 2006–2011 anyway. **Decision:** SoCal metrics come from public aggregates (Realtor.com county/ZIP, Zillow county/ZIP, Redfin metro, C.A.R. county). The listing-level reconstruction in Phase 1B (snapshot actives, CDOM, relist share, tier splits) is deferred, and a ready-to-run spec is in `gaps.md`. |
| Paid feeds (ATTOM API, Cotality, Black Knight/ICE) | ❌ no credentials | — | Gap |

## Plan changes forced by the inventory

1. **No listing-level SoCal data**, so price-tier splits come from Zillow ZHVI tiers (bottom, middle, top third), not from fixed $ bands. The $750K/$1.5M/$3M bands are a gap. CDOM, relist share and withdrawn/expired share are gaps; Realtor.com's "pending ratio" and price-reduced share, and Zillow's price-cut share, substitute for them.
2. **2006–2011 SoCal liquidity** comes from C.A.R. (Unsold Inventory Index, median time on market, sales) where available.
3. **The national 2006–2011 sellers/buyers backcast** uses Census new-home inventory ÷ sales (from 1963) plus any NAR existing-home inventory ÷ sales points we can retrieve, validated against the Redfin points over 2013–2026.

## Update after execution (2026-12-17)

The inventory above was the plan. Here is what actually happened:

| Source | Outcome |
|---|---|
| **CRMLS** | Reached through the agency's own IDX gateway (a server-side proxy to the Trestle feed), so no client secret was needed in this sandbox. The mirror is complete only from **Jul 2026**, so CRMLS is used for a current-segment snapshot (price tiers, property types, sub-markets, Rancho Santa Margarita), not for history. Coverage checks: closings match 97% of Redfin's count; pendings (Pending + Active Under Contract) match Realtor.com at 96–115%. Withdrawn and expired statuses are not served. Listing-level rows stay local and gitignored. Only aggregates with n ≥ 10 are published. **Licence:** The agency holds written confirmation that its CRMLS/Trestle data may be used for this analysis (stated by the agency, 2026-12-17). |
| **Shiller** | Obtained (Fig3-1.xls via the shillerdata.com asset host): real home price index from 1890 (`g_shiller`). |
| **NAR history** | Rebuilt from NAR releases and press quotes (`f_nar_history`, 226 quoted figures). HUD's mirror was blocked. Values are labelled as quoted. |
| **Redfin** | The current Data Center CSVs (redfin-public-data S3 bucket) worked: buyers-and-sellers monthly for the country and top-50 metros from 2013, plus 31 quoted figures from Redfin news articles. |
| **MBA / Fannie / Realtor.com / UCLA forecasts** | Partly blocked. The consensus comparison uses the sources that could be retrieved (see `gaps.md`). |

**Plan change 1 above was reversed:** fixed $ price tiers (<$750K, $750K–1.5M, $1.5–3M, >$3M) came from CRMLS for the current snapshot. Zillow tiers are still used for history.
