# Market study code: how to reproduce

Everything runs from the `market_study/` folder. Python 3.13 with the pinned packages in `../requirements.txt`; Node 18+ for the deck.

```bash
cd market_study
pip install -r requirements.txt
# Chart export (kaleido) needs a Chromium binary:
export BROWSER_PATH=/path/to/chromium   # in the build sandbox: /opt/pw-browsers/chromium-1243/chrome-linux64/chrome
```

Run every script with `python3 -I code/<script>.py` (the `-I` flag keeps downloaded files from shadowing imports; see `CONVENTIONS.md`). Downloads are cached in `data/raw/`. Pass `--refresh` to a pull script to fetch again.

## Run order

| Step | Script | What it does | Writes |
|---|---|---|---|
| 1a | `01a_pull_national.py` | FRED, Census (NRS/HVS), FHFA HPI + NMDB, NY Fed CCP, Fed Board, Freddie Mac PMMS | `data/clean/a_*` |
| 1b | `01b_pull_trackers.py` | Redfin Data Center (buyers vs sellers, tracker, price drops), Realtor.com, Zillow; ZIP-county crosswalk | `data/clean/b_*` |
| 1c | `01c_car.py`, `01c_nar.py`, `01c_attom.py`, `01c_quotes.py`, `01c_forecasts.py`, then `01c_sources_log.py` | C.A.R. releases, NAR release PDFs and RCI, ATTOM, quoted distress figures, consensus forecasts | `data/clean/c_*` |
| 1d | `01d_pull_crmls_gateway.py` | CRMLS listing records through the agency's IDX gateway. **Listing-level output stays local** (`data/clean/d_*` is gitignored). | `data/clean/d_*` (local only) |
| 1e | `01e_pull_car_history.py` | C.A.R. historical workbooks (1990+) | `data/clean/e_*` |
| 1f | `01f_nar_history.py` | NAR 1999–2012 history from releases and quoted figures | `data/clean/f_*` |
| 1g | `01g_shiller.py` | Shiller real home price index (1890+) | `data/clean/g_shiller.parquet` |
| 2 | `02_build_panel.py` | Monthly national and county panels | `data/derived/*_monthly.parquet` |
| 3 | `03_proxy_backcast.py` | Redfin-gap proxy, validation, 2005–12 backcast with bands | `data/derived/backcast_*`, `proxy_backcast_results.json` |
| 3d | `03d_crmls_segments.py` | CRMLS aggregates by tier, type, sub-market and ZIP, suppressing cells with n < 10 | `data/derived/crmls_*.csv`, `output/crmls_*.md` |
| 4 | `04_scorecard_sai.py` | Pre-registered scorecard, verdicts, Seller Advantage Index | `scorecard_*`, `sai_*` |
| 5 | `05_forecast.py` | 2027–29 ensemble, backtest, scenarios, consensus comparison | `forecast_*`, `output/forecast_notes.md` |
| 6 | `06_analysis.py` | Event study, downturn comparison, decomposition, breaks, leading indicators, robustness | `data/derived/*` |
| 7 | `07_charts.py` | All charts (PNG + interactive HTML) | `output/charts/` |
| 8 | `08_merge_docs.py` | Merges `data/sources_log_*.csv`, `gaps_*.md`, `dict_*.md` | `sources_log.csv`, `gaps.md`, `data_dictionary.md` |
| 9 | `09_report.py` | Self-contained HTML report, then the PDF via headless Chromium | `output/Market_Report.{html,pdf}` |
| 10 | `10_spot_checks.py` | Re-reads about 20 headline numbers from raw files | `data/derived/spot_checks.csv` |
| 11 | `11_splice_checks.py` | Overlap checks between sources and vintages | `data/derived/splice_checks.csv` |
| deck | `deck/build_deck.js` | 19-slide PowerPoint (pptxgenjs) | `output/Market_Deck.pptx` |

### Deck

```bash
cd code/deck
npm install pptxgenjs@3.12.0           # node_modules/ is gitignored
export PPTX_SKILL_DIR=/path/to/pptx-skill   # provides scripts/apply_theme.js
NODE_PATH=$PWD/node_modules node build_deck.js deck_data.json ../../output/Market_Deck.pptx
```

`deck_data.json` holds the few numbers the native charts need (residual drift, SoCal months' supply, decomposition, forecast). They are taken from `data/derived/`.

## Notes

- `common.py` has shared paths, the palette (today #257DE0, 2008 #F47230, third series #00B894) and chart export. `a_fetch.py` and `01c_lib.py` hold the cached, logged, retrying HTTP helpers.
- **CRMLS (step 1d)** goes through the agency's own website gateway, which forwards to the Trestle feed server-side, so no credentials are stored here. Only aggregates with n ≥ 10 leave the machine. The agency holds written confirmation that its CRMLS/Trestle data may be used for this analysis; publication stays aggregate-only. The gateway serves statuses Active, Pending, Active Under Contract, Coming Soon and Closed (not Withdrawn or Expired). Pull all five: `--status "Active,Pending,Closed,Active Under Contract,Coming Soon"`.
- Some sources can't be scripted end to end: NAR history before 2013, distress figures and some forecasts are **quoted** from press releases or search results. Each sits in `data/raw/<source>/quoted_figures.csv` with its URL and verbatim text.
- Seasonal adjustment (STL) is done in the analysis steps, never in the pull scripts.
