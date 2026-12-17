# CRMLS segment read: SoCal, Dec 2026

**Data:** CRMLS (agency Trestle IDX gateway; analytic use confirmed in writing by the agency). Closings are Jul–Nov 2026; actives are as of 2026-12-17. Land and leases are excluded and cells with n < 10 are suppressed. Months' supply = actives ÷ average monthly closings. CIs are in `data/derived/crmls_effects.csv`.

## Validation
The mirror captures **97% of Redfin's closed count** for Jul–Oct (92–102% in every county-month); medians match Redfin within about 1%. No county is below 70%, so the mirror is **fit for segment shares** in this window. H1 2026 is sparse (about 2,500 closings a month vs 12,300), so no trends are drawn.

## Findings
- **SoCal:** 3.8 months' supply, $807K median, 99.8% sale-to-list, 26-day closed DOM.
- **Luxury is the weakest pocket.** Over $3M there are 7.1 months of supply, against 4.1 under $750K (1.71×, CI 1.62–1.80) and 3.1 for $750K–1.5M (2.31×). Luxury sells at 97.1% of list (−2.9 pp), and only 18% sells above list (−13 pp). Luxury sellers cut less often (30% vs 44%) but deeper (4.9% vs 3.4%). IE luxury runs 16–18 months.
- **The Inland Empire is looser than the coast:** 4.5 vs 3.5 months (1.29×, CI 1.25–1.32), with closed DOM 9 days longer. Sale-to-list is the same.
- **Condos are weaker than SFRs:** 4.4 vs 3.1 months (1.39×). Their above-list share is 13.5 pp lower and closed DOM 11 days longer. Manufactured (6.5 months) and multi-family (7.8) are the slowest types.
- **Strongest:** SD SFR (2.2 months, 15-day DOM), OC SFR (2.3), and SD/OC $750K–1.5M (2.2–2.3). The widest gap is **Riverside condo/townhome at 6.9 months vs OC SFR at 2.3 (3.1×)**.
- **Counties:** Ventura 2.8, OC 2.8, SD 2.9, LA 4.2, SB 4.3, Riverside 4.6. OC pairs tight supply with the weakest pricing (99.0% of list).
- **ZIPs** (538 with ≥25 closings): the tightest are 92673 San Clemente (1.1), 92124 San Diego (1.2) and 91207 Glendale (1.2). The loosest are central LA 90006 (23.6) and 90015 (20.0) and Malibu (15.6).
- **South OC cities:** San Clemente 1.7, Mission Viejo 2.0, Laguna Niguel 2.0, Aliso Viejo 2.1, **RSM 2.1**, Ladera Ranch 2.5, Laguna Hills 2.6, Trabuco Canyon 2.6, Dana Point 2.9, Lake Forest 3.2, Irvine 3.4, Coto de Caza 3.9.

## Rancho Santa Margarita (ZIPs 92688 + 92679)
| Metric | RSM | OC | SoCal |
|---|---:|---:|---:|
| Actives / pendings | 153 / 39 | 4,812 / 1,472 | 44,210 / 12,944 |
| Avg monthly closed | 58.8 | 1,705 | 11,661 |
| Months' supply | **2.6** | 2.8 | 3.8 |
| Pending ratio | 0.26 | 0.31 | 0.29 |
| Median DOM, closed | 28.5 | 22 | 26 |
| Median age of actives | 69 | 65 | 70 |
| Actives > 90 days | 33% | 35% | 38% |
| Actives with a price cut | **55%** | 44% | 41% |
| Median cut | 2.6% | 3.3% | 3.4% |
| Sale-to-final-list | 99.0% | 99.0% | 99.8% |
| Above / at / below list | 24/17/59% | 26/17/57% | 31/18/50% |
| Median close price | $1.18M | $1.20M | $807K |

- Contract activity in RSM is a little slower than across OC: 0.26 pendings per active vs 0.31 (SoCal 0.29). San Diego has the most contract activity of the six counties (0.37); Riverside the least (0.26).
- RSM is **32% tighter than SoCal** (ratio 0.68, CI 0.56–0.83) and in line with OC (0.92, CI 0.75–1.12).
- Its one weak spot is pricing. Cuts are 11 pp more common than across OC (±8 pp) but shallower: sellers list high and trim.
- The two ZIPs differ. **92688** has 2.2 months of supply, sells at 100.0% of list, closes in a median 22 days at $825K, and ranks 24th tightest of 78 OC ZIPs. **92679** (Coto, Trabuco, Dove Canyon) has 3.0 months and 37 days, sells at 98.3% of list at a median $1.71M, and ranks 47th.

## Caveats
- **Pendings = Pending + Active Under Contract**, the definition Realtor.com uses. On that basis CRMLS pendings are 96–115% of Realtor.com's count in every county. (Before Active Under Contract was pulled on 2026-12-17, pendings ran 27–62% short.)
- **Coming Soon** listings (712 across SoCal, about 1.6% of actives; OC highest at 2.8%; 7 in RSM) are excluded from actives. Shadow supply waiting to list is small.
- **Not available from the feed:** withdrawn, expired and canceled listings, so relist and withdrawal shares are not reported.
- **Active DOM in the feed is stale**, so the age of actives is pull date − on-market date.
- **Price-cut share is lifetime** (any cut over the listing's life), not monthly like Redfin's (about 16%).
- Sale-to-list uses the final list price, not the original.
- **Seasonality:** December actives over Jul–Nov closings reads low, so compare segments with each other.
- **Gaps:** `isAssumable` is unpopulated (100% False), so the assumable share is not reported. YearBuilt is not exposed, so **new construction cannot be segmented**.
- C.A.R.'s LA and SB SFH medians run 8–9% below CRMLS; Redfin agrees with CRMLS, so this is a definition difference.
