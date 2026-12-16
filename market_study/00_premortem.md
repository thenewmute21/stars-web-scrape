# Phase 0 — Pre-mortem

*Written 2026-12-16, before any data was pulled or analysed.*

**Premise:** It is early 2027 and the study has failed. A competitor, journalist or client has publicly taken apart the agency's "worse than 2008" claim. Below are the most likely reasons, ranked by likelihood × damage, and the mitigation built into the plan for each.

| # | Failure mode | How it would kill the study | Mitigation built in | Where enforced |
|---|---|---|---|---|
| 1 | **Metric mismatch.** Redfin's "% more sellers than buyers" starts in 2013, and there is no official pre-2013 equivalent. | The claim "biggest gap on record" quietly extends a 2013-start series back to 2006. | We build a transparent proxy (active listings ÷ pending or closed sales, from long-history series such as NAR, Census and Realtor.com). We validate it against Redfin's published values over the overlap and report R², RMSE and lead/lag **before** using it to backcast. Backcasts are always dashed, with a band and a visible marker at the 2013 data start. | `code/03_proxy_backcast.py`, chart `redfin_extended` |
| 2 | **Definition drift.** MLS, Redfin, Realtor.com, Zillow and NAR all define "active", "DOM" and "sale" differently. | Two series from different sources get spliced, and the jump at the seam is reported as a real market move. | `data_dictionary.md` records each source's definitions. **No splicing without a bridge-period overlap test** (level ratio, correlation, mean absolute gap). Each source stays in its own column, labelled. | `code/02_clean.py`, `data_dictionary.md` |
| 3 | **Survivorship / relisting bias.** DOM resets on relist. | Today's DOM looks shorter than it really is, which understates weakness. | Use CDOM where available. Track delistings. If only DOM is available, say so explicitly. | `gaps.md` |
| 4 | **Seasonality.** | A November reading gets compared with a spring reading. | Use YoY comparisons, same-month comparisons, or STL seasonal adjustment. Percentile ranks use same-month or seasonally adjusted values. | `code/04_analysis.py` |
| 5 | **Structural differences between 2008 and 2026.** | "Worse" gets judged on one metric while the opposite holds on distress and equity. | A pre-registered, multi-dimension test (§2C, below). Distress is reported as its own dimension. | `Findings.md` |
| 6 | **Confusing price with volume.** | A buyer's market with flat or rising nominal prices gets called a "crash". | Price, liquidity, supply and distress are kept as separate lenses, and "buyer's market" (a ratio) is kept separate from "price crash" (a level change). Real and nominal prices are shown side by side. | Report §2008 comparison |
| 7 | **Trestle/CRMLS access.** | No listing-level SoCal history, or a breach of licence terms. | Inventory access first. If there is no access, fall back to public aggregates (Realtor.com county/metro data, Redfin metro data, Zillow county data, C.A.R. reports) and document the substitution. Only aggregates are ever published. An IDX licence is a *display* licence, and its use for analytics must be confirmed with CRMLS. | `gaps.md`, `99_postmortem.md` |
| 8 | **Narrative bias.** The agency *wants* "worse than 2008". | Results get cherry-picked. | The falsification criteria below are written **now**, before seeing any data. Every failure of the thesis is reported. The post-mortem includes the strongest counter-argument. | This file and `Findings.md` |
| 9 | **Over-confident forecasts.** | Point forecasts get presented as facts. | Three scenarios with probabilities that sum to 100%, prediction intervals, a rolling-origin backtest with MAPE and interval coverage, and a "what would change my mind" section. | `code/05_forecast.py` |
| 10 | **Stale or revised data.** | Numbers no longer match the source after revisions. | `sources_log.csv` records the pull date, vintage and URL of every series. Raw files are kept unchanged in `data/raw`. | `sources_log.csv` |
| 11 | **Unverifiable headline numbers.** The brief quotes Redfin at 72.6% for Nov 2026 and 46.4% for Nov 2025. | We repeat a number we never retrieved. | Every input number is retrieved from the source or marked **"as quoted in brief — not independently verified"**. | `gaps.md` |
| 12 | **Sandbox network limits.** The research environment blocks many primary hosts (FRED, Census, Zillow, FHFA, BLS). | Gaps are filled with remembered or invented numbers. | **No numbers from memory.** Substitute official mirrors where they exist, and log each substitution. If a series can't be retrieved, it is a gap, not a guess. | `gaps.md` |
| 13 | **Compliance.** | Fair Housing, DRE advertising or MLS rules are violated in marketing copy. | Playbook copy is reviewed against Fair Housing guidance (no steering or protected-class language), carries disclaimers, and publishes no listing-level data. | `Agent_Playbook.md` |

## Pre-registered test (fixed before results; do not edit after Phase 3 begins)

**Thesis H1:** "The market through late 2026 is a worse seller's market than 2008, or than any previously recorded period."

The comparison windows are **today** (latest 3-month average available, target Sep–Nov 2026) versus the **2008 window** (the worst 3-month average of each metric during 2007-07 to 2011-12, i.e. the best case for H1). Each metric is also ranked against its full available history.

| Dimension | Weight | Metrics (sign: higher = worse for sellers) | H1 holds on this dimension if… |
|---|---|---|---|
| **Liquidity** | 30% | months' supply ↑, DOM ↑, sales volume (SAAR) ↓, pending ÷ active ↓ | ≥ 2/3 of the available metrics are worse today than the 2008 window |
| **Pricing power** | 25% | real YoY price ↓, sale-to-list ↓, share with a price cut ↑ | same ≥ 2/3 rule |
| **Supply imbalance** | 25% | sellers-to-buyers gap (published, or proxy) ↑, active ÷ sales ↑, new listings ÷ pendings ↑ | the gap or proxy is higher today than the 2008-window estimate **outside** the proxy's 80% band |
| **Financial stress** | 20% | foreclosure starts ↑, distressed share ↑, serious delinquency ↑, negative equity ↑ | ≥ 2/3 worse today |

**Overall verdict:** H1 is **Proved** if today is worse on dimensions carrying >50% of the weight, **and** each of those is individually supported at ≥ moderate confidence. It is **Partially** proved if one or two dimensions are worse. It is **Disproved** if none are worse. It is **Inconclusive** if data gaps cover >50% of the weight.

**"Worst ever recorded"** may be claimed for a metric only when:
1. today's value is the maximum (or minimum) of the *full available history* of that exact series, and
2. the claim states the series name, the geography and the start date.

**Falsification (written in advance):** H1 is false if months' supply, DOM *and* the foreclosure/distress share are all below their 2008-window values, even if Redfin's 2013+ gap is a record.

## Fallback hierarchy if primary sources are unavailable

1. Primary agency (FRED / Census / NAR / Redfin / Realtor.com / Zillow / C.A.R.) via direct download.
2. The same data through an official mirror (e.g. a FRED series via an ALFRED/Fed release page, Realtor.com's research S3 bucket).
3. A published figure in a primary-source press release, quoted with its URL. Point values only, never a constructed series.
4. Mark as a **gap**. Never estimate silently.
