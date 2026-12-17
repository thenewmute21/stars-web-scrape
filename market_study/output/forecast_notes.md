# Phase 4 forecast 2027-29: US and Southern California
Run 2026-12-17; data to Nov 2026 (C.A.R. Oct). Code `code/05_forecast.py`; tables `data/derived/forecast_*.csv`.

## Methods
- **Statistical:** SARIMAX(1,1,0) on log SA series (scenario rate and unemployment exogenous); damped-trend ETS. SoCal is STL-adjusted with data up to each origin only.
- **Structural:** AR(1)-error regressions on (i) **lock-in share**: NMDB loans with a rate below market minus 1pp (uniform buckets, >=6% = 6-8%; projected at the observed 1.6%/qtr decay; now 78%); (ii) **log PTI**: P&I on 80% of the 12-month-lagged median price at PMMS / (private AHE x 173h), an index; (iii) unemployment. Price: 12-month growth on months' supply and unemployment. Wrong-signed regressors are dropped (mostly PTI, collinear with lock-in). US lock-in effect is small: -0.0009 on sales, -0.0008 on new listings (log-pts per pp).
- **Scenario overlay:** 2012-26 has no recession, so Bull/Bear deviations are half ensemble, half 1976-2019 elasticities (e.g. US new-home sales -0.083 per rate pp, -0.062 per unemployment pp).
- **CA insurance/tax drag:** no sourced data, so qualitative: wider SoCal bands and a Bear local job shock.
- **Analogs:** 1982 rate peak (Oct 1981, Census new homes); 1990s California downturn (Jan 1991, C.A.R.); 2010-13 (Jan 2010, Census + C.A.R.). Base = mean, Bull = 1982, Bear = 1991.
- **Ensemble:** inverse-error weights; bands = centred 10/90% backtest error quantiles (2029 scaled by sqrt horizon); rate bands = unconditional PMMS dispersion.

## Backtest (origins 2016-01..2024-06, 6-monthly; MAPE % of 12-month average; gap MAE pp)
| h12 error | SARIMAX | ETS | Struct | Analog | Ensemble (cov80) |
|---|---|---|---|---|---|
| SoCal dom | 16.4 | 17.7 | 14.2 | 36.2 | 16.2 (76%) |
| SoCal gap | 13.7 | 14.9 | 14.4 | - | 14.0 (73%) |
| SoCal inventory | 8.9 | 8.3 | 9.2 | 10.2 | 9.0 (65%) |
| SoCal months_supply | 18.1 | 18.6 | 21.3 | 22.5 | 19.0 (71%) |
| SoCal price | 4.1 | 3.8 | 3.6 | 4.2 | 3.5 (76%) |
| SoCal sales | 8.3 | 9.2 | 7.1 | 13.2 | 7.9 (71%) |
| US dom | 8.3 | 7.6 | 9.4 | 12.6 | 9.0 (76%) |
| US gap | 6.9 | 6.8 | 7.0 | - | 6.9 (71%) |
| US inventory | 5.5 | 5.2 | 6.0 | 5.7 | 4.8 (76%) |
| US months_supply | 9.2 | 10.1 | 11.5 | 13.5 | 9.6 (71%) |
| US new_listings | 3.1 | 3.8 | 3.4 | - | 3.3 (76%) |
| US price | 5.0 | 4.8 | 2.3 | 4.2 | 3.2 (71%) |
| US sales | 5.5 | 5.7 | 5.4 | 9.0 | 5.7 (71%) |

No model dominates (best: structural 5, sarimax 4, ets 4); analogs are worst on 8/10 series. Model 80% bands under-cover (median 65%); ensemble leave-one-out coverage is 65-76%, so true uncertainty is wider. Realised exogenous paths changes error by -0.4pp (median).

## Scenarios
| Scenario | Prob | Rate 27/28/29 | US unemp. 27/28/29 | US sales 2027 | US price 2028 | SoCal price 2028 |
|---|---|---|---|---|---|---|
| Base | 50% | 7.0/6.6/6.4 | 4.1/4.2/4.2 | 3.21M | $391k | $890k |
| Bull | 15% | 6.6/5.9/5.8 | 4.0/4.0/4.0 | 3.31M | $394k | $908k |
| Bear | 35% | 7.4/6.9/6.5 | 4.9/5.8/5.7 | 3.03M | $380k | $817k |

- **Base:** PMMS glides to 6.7% by Dec-2027 (2027 avg = Redfin/NAR mean); unemployment = SEP median.
- **Bull:** PMMS 6.0% by Dec-2027, 5.75% in 2028-29; unemployment flat.
- **Bear:** Stagflationary layoffs: PMMS >7% through 2027; US unemployment 5.5% by Dec-2027, 6.0% mid-2028; AI tech/white-collar disruption adds +0.5pp in SoCal beyond its US beta. SoCal unemployment beta 1.25.

Probabilities: 50% of backtest outcomes moved half-way to a Bull/Bear deviation (non-base mass), split by indicators: rate 6m chg +0.7 (bear), gap 3m chg +13.1 (bear), new listings YoY -5.4 (bear), pendings YoY -14.3 (bear), unemployment 12m chg -0.5 (bull).

| Base p50 [p10-p90] | US 2027 | US 2029 | SoCal 2027 | SoCal 2029 |
|---|---|---|---|---|
| sales | 3.21M [2.98M..3.49M] | 3.41M [2.42M..4.12M] | 136k [122k..154k] | 145k [91k..165k] |
| inventory | 1.54M [1.46M..1.68M] | 1.54M [1.25M..1.90M] | 61k [53k..73k] | 60k [44k..81k] |
| months_supply | 4.5 [3.9..5.3] | 4.2 [2.4..6.8] | 4.2 [3.3..5.4] | 3.6 [1.7..6.4] |
| dom | 53.1 [48.7..59.6] | 48.9 [30.6..69.4] | 48.7 [38.5..61.1] | 46.0 [21.5..62.2] |
| price | $386k [$373k..$405k] | $399k [$368k..$449k] | $877k [$846k..$923k] | $917k [$821k..$1122k] |
| gap | 73.9 [68.4..89.7] | 73.0 [30.0..104.1] | 63.1 [53.6..92.2] | 54.2 [-12.2..91.9] |
| sai | -0.84 [-1.07..-0.62] | -0.57 [-1.22..+0.25] | -0.33 [-0.63..-0.00] | -0.12 [-0.88..+0.87] |

Sales = Redfin counts (x1.148 for NAR basis); SoCal price = C.A.R. regional SFH median; real prices (Nov-2026 $) in CSV. SAI (sai_equal) comes from a bridge regression on our paths (R2 US 0.99, SoCal 0.93; now -0.94 and -0.20).

## Triggers (data month)
- **Bull:** PMMS < 6.5% for 4 weeks by Jun 2027; pendings YoY > +5% for 3 months by May 2027 (now -14%); new listings YoY > +5% by Jun 2027 (now -5%); gap < 50% by Jul 2027 (now 73%).
- **Base:** PMMS 6.6-7.2% through Q2 2027; unemployment 4.0-4.4%; pendings YoY within ±5% by Apr 2027; months' supply 4.3-5.0 in Jun 2027 (now 4.6).
- **Bear:** unemployment (3-month avg) >= 4.6% by Jun 2027; SoCal unemployment +1pp YoY by Mar 2027; payrolls negative 2 of 3 months; pendings YoY < -10% through Mar 2027; gap > 80% by Apr 2027.

## Consensus (2027)
Sales % 2027: Redfin 1.5, NAR 0, C.A.R. CA 3.7 (ours US -6.7, SoCal -0.8); Price % 2027: Redfin 0, NAR 0, C.A.R. CA 1.4 (ours US -1.4, SoCal -0.4); ZHVI Nov-Nov %: Zillow 0.5 (ours 0.31); PMMS 2027: Redfin 7.1, NAR 6.8, C.A.R. 6.6 (ours 6.95). We are more bearish on 10 of 16 comparisons, mainly because of the weak late-2026 exit rate (pendings -14% YoY at 7.22%). Fannie Mae, MBA, Realtor.com and UCLA are unverified and not compared.

## What would change my mind
1. Pendings positive YoY with rates > 7%: demand less rate-sensitive; raise sales.
2. New listings rising despite high rates: weaker lock-in; more inventory, softer prices.
3. PMMS < 6.5% via spread compression: shift weight to Bull.
4. Sub-4% loans paying off faster than 1.6%/qtr (NMDB): more unlock.
5. Unemployment ~4% through mid-2027 and a retreating gap: cut Bear.
6. Sourced CA insurance/tax cost data: quantify the CA drag.
