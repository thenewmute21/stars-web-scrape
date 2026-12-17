"""Phase 3: event study, downturn comparisons, buyers-vs-sellers decomposition, structural breaks,
leading indicators, cross-source reconciliation, robustness. Writes tables to data/derived/ and a JSON summary."""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
import ruptures as rpt
from statsmodels.stats.diagnostic import breaks_cusumolsresid
from statsmodels.tsa.stattools import grangercausalitytests
import statsmodels.api as sm

from common import CLEAN, DERIVED

warnings.filterwarnings("ignore")
nat = pd.read_parquet(DERIVED / "national_monthly.parquet")
soc = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
fred = pd.read_parquet(CLEAN / "a_fred.parquet")
bs = pd.read_parquet(CLEAN / "b_redfin_buyers_sellers.parquet")
sai = pd.read_parquet(DERIVED / "sai_national.parquet")
sai_soc = pd.read_parquet(DERIVED / "sai_socal.parquet")
OUT = {}
cpi = nat["cpi"].interpolate(limit=1)


def fser(name, geo="United States"):
    d = fred[(fred.series == name) & (fred.geo == geo)].drop_duplicates("date", keep="last")
    return d.set_index(pd.to_datetime(d["date"]))["value"].sort_index()


def soc_s(metric, geo):
    return soc[(soc.metric == metric) & (soc.geo == geo)].set_index("date")["value"].sort_index().asfreq("MS")


# ---------------- 1. Event study (aligned at real-price peak) ----------------
real_cs = nat["real_cs_nat"]
pk1 = real_cs.loc["2004":"2008"].idxmax()
pk2 = real_cs.loc["2020":"2026"].idxmax()
OUT["event_peaks_national"] = {"cycle_2006": str(pk1.date()), "cycle_2022": str(pk2.date()),
                               "basis": "CPI-deflated S&P CoreLogic Case-Shiller National (SA)"}


def align(s, peak, n_before=12, n_after=72, index_to_peak=False):
    out = {}
    for k in range(-n_before, n_after + 1):
        d = peak + pd.DateOffset(months=k)
        out[k] = s.get(d, np.nan)
    o = pd.Series(out)
    if index_to_peak:
        o = o / o.loc[0] * 100
    return o


ev_rows = []
ev_specs = {
    "real_price_index": (real_cs, True), "nh_months_supply": (nat["nh_months_supply"], False),
    "nh_sales_index": (nat["nh_sales_saar"], True), "unrate": (nat["unrate"], False),
    "mort30": (nat["mort30"], False), "dlq_90plus_banks": (fser("fred_delinq_sfr_mort_banks").resample("MS").last().ffill(limit=2), False),
    "sai_equal": (sai["sai_equal"], False),
}
for name, (s, idx) in ev_specs.items():
    for lab, pk in (("2006 cycle", pk1), ("2022 cycle", pk2)):
        a = align(s, pk, index_to_peak=idx)
        for k, v in a.items():
            ev_rows.append(dict(geo="United States", metric=name, cycle=lab, peak=str(pk.date()), month=k, value=v))
# SoCal: county real median price peaks (3-mo avg), 3 cycles
soc_peaks = {}
for g in ["Los Angeles County, CA", "Orange County, CA", "San Diego County, CA", "Riverside County, CA",
          "San Bernardino County, CA", "Ventura County, CA", "California"]:
    rm = (soc_s("car_median_price", g).rolling(3).mean() / cpi.reindex(soc_s("car_median_price", g).index))
    peaks = {"1990 cycle": rm.loc["1989":"1992"].idxmax() if rm.loc["1989":"1992"].notna().any() else None,
             "2006 cycle": rm.loc["2004":"2008"].idxmax(), "2022 cycle": rm.loc["2021":"2026"].idxmax()}
    soc_peaks[g] = {k: (str(v.date()) if v is not None else None) for k, v in peaks.items()}
    for lab, pk in peaks.items():
        if pk is None:
            continue
        for name, s, idx in (("real_median_index", rm, True), ("uii", soc_s("car_months_supply", g).rolling(3).mean(), False),
                             ("dom", soc_s("car_dom", g).rolling(3).mean(), False)):
            for k, v in align(s, pk, index_to_peak=idx).items():
                ev_rows.append(dict(geo=g, metric=name, cycle=lab, peak=str(pk.date()), month=k, value=v))
ev = pd.DataFrame(ev_rows)
ev.to_csv(DERIVED / "event_study.csv", index=False)
OUT["event_peaks_socal"] = soc_peaks
# headline: where is the 2022 cycle at its latest month vs 2006 cycle at the same month
hl = []
for (g, m), d in ev.groupby(["geo", "metric"]):
    p = d.pivot_table(index="month", columns="cycle", values="value")
    if "2022 cycle" not in p or "2006 cycle" not in p:
        continue
    last = p["2022 cycle"].last_valid_index()
    if last is None or last <= 0:
        continue
    hl.append(dict(geo=g, metric=m, months_since_peak=int(last), cycle_2022=p.loc[last, "2022 cycle"], cycle_2006=p.loc[last, "2006 cycle"],
                   cycle_1990=p.loc[last, "1990 cycle"] if "1990 cycle" in p else np.nan,
                   cycle_2006_worst_0_72=(p["2006 cycle"].loc[0:].min() if m in ("real_price_index", "nh_sales_index", "sai_equal", "real_median_index")
                                          else p["2006 cycle"].loc[0:].max())))
pd.DataFrame(hl).to_csv(DERIVED / "event_study_headline.csv", index=False)
OUT["event_headline"] = pd.DataFrame(hl).round(2).to_dict(orient="records")

# ---------------- 2. Downturn comparisons ----------------
fhfa_at = fser("fred_fhfa_hpi_allt").resample("MS").last().interpolate(limit=2)
real_fhfa_at = fhfa_at / cpi.reindex(fhfa_at.index)
ca_sales = soc_s("car_sales_saar", "California")
ca_uii = soc_s("car_months_supply", "California").rolling(3).mean()
ca_dom = soc_s("car_dom", "California").rolling(3).mean()
ca_real_med = (soc_s("car_median_price", "California").rolling(3).mean() / cpi.reindex(soc_s("car_median_price", "California").index))
ca_un = soc_s("unrate", "California")
EPIS = {"1980-82": ("1979-01", "1983-12"), "1990-96 (CA)": ("1989-01", "1997-12"), "2006-12": ("2005-06", "2012-12"), "2022-26": ("2022-01", "2026-12")}


def drawdown(s, a, b):
    w = s.loc[a:b].dropna()
    if len(w) < 6:
        return np.nan, None, None
    pk = w.idxmax()
    tr = w.loc[pk:].idxmin()
    return (w.loc[tr] / w.loc[pk] - 1) * 100, str(pk.date())[:7], str(tr.date())[:7]


drows = []
for ep, (a, b) in EPIS.items():
    def mx(s): w = s.loc[a:b].dropna(); return (float(w.max()), str(w.idxmax().date())[:7]) if len(w) else (np.nan, None)
    def mn(s): w = s.loc[a:b].dropna(); return (float(w.min()), str(w.idxmin().date())[:7]) if len(w) else (np.nan, None)
    r = {"episode": ep, "window": f"{a}..{b}"}
    r["US real price drawdown % (FHFA all-transactions, CPI-defl.)"], r["us_dd_peak"], r["us_dd_trough"] = drawdown(real_fhfa_at, a, b)
    r["US real price drawdown % (Case-Shiller, CPI-defl.)"] = drawdown(real_cs, a, b)[0]
    r["US max months' supply, new homes"], r["us_nh_ms_month"] = mx(nat["nh_months_supply"])
    nhs = nat["nh_sales_saar"]; w = nhs.loc[a:b]
    r["US new-home sales peak-to-trough %"] = drawdown(nhs, a, b)[0]
    r["US max unemployment %"], _ = mx(nat["unrate"])
    r["US max 30y mortgage rate %"], r["mort_month"] = mx(nat["mort30"])
    r["US max bank SFR delinquency %"], _ = mx(fser("fred_delinq_sfr_mort_banks").resample("MS").last().ffill(limit=2))
    r["CA real median price drawdown % (C.A.R.)"] = drawdown(ca_real_med, a, b)[0]
    r["CA max months' supply (C.A.R. UII, 3mo)"], r["ca_uii_month"] = mx(ca_uii)
    r["CA max median DOM (C.A.R., 3mo)"], _ = mx(ca_dom)
    r["CA sales SAAR peak-to-trough %"] = drawdown(ca_sales, a, b)[0]
    r["CA max unemployment %"], _ = mx(ca_un)
    for g, lab in (("Orange County, CA", "OC"), ("Riverside County, CA", "Riverside"), ("Los Angeles County, CA", "LA")):
        r[f"{lab} max months' supply (C.A.R. UII, 3mo)"], _ = mx(soc_s("car_months_supply", g).rolling(3).mean())
        rmg = soc_s("car_median_price", g).rolling(3).mean() / cpi.reindex(soc_s("car_median_price", g).index)
        r[f"{lab} real median drawdown %"] = drawdown(rmg, a, b)[0]
    drows.append(r)
down = pd.DataFrame(drows)
down.to_csv(DERIVED / "downturn_comparison.csv", index=False)
OUT["downturns"] = down.round(2).to_dict(orient="records")

# ---------------- 3. Buyers vs sellers decomposition ----------------
dec = []
for geo in bs.geo.unique():
    d = bs[bs.geo == geo].pivot_table(index="date", columns="series", values="value")
    S, B = d["rf_bs_sellers"], d["rf_bs_buyers"]
    last = S.dropna().index.max()
    for ref_lab, ref in (("YoY", [last - pd.DateOffset(years=1)]),
                         ("vs 2017-19 same month", [pd.Timestamp(f"{y}-{last.month:02d}-01") for y in (2017, 2018, 2019)])):
        ref = [x for x in ref if x in S.index and pd.notna(S.get(x))]
        if not ref:
            continue
        s0, b0 = S.loc[ref].mean(), B.loc[ref].mean()
        s1, b1 = S.loc[last], B.loc[last]
        dlns, dlnb = np.log(s1 / s0), np.log(b1 / b0)
        tot = dlns - dlnb
        dec.append(dict(geo=geo, comparison=ref_lab, month=str(last.date())[:7], sellers_then=s0, sellers_now=s1, buyers_then=b0, buyers_now=b1,
                        sellers_chg_pct=(s1 / s0 - 1) * 100, buyers_chg_pct=(b1 / b0 - 1) * 100,
                        gap_then=(s0 / b0 - 1) * 100, gap_now=(s1 / b1 - 1) * 100,
                        share_of_change_from_more_sellers=dlns / tot * 100 if tot else np.nan,
                        share_of_change_from_fewer_buyers=-dlnb / tot * 100 if tot else np.nan))
dec = pd.DataFrame(dec)
dec.to_csv(DERIVED / "buyers_sellers_decomposition.csv", index=False)
OUT["decomposition"] = dec.round(1).to_dict(orient="records")

# ---------------- 4. Structural breaks ----------------
brk = {}
for name, s in {"rf_gap_US": nat["rf_gap"], "sai_equal_US": sai["sai_equal"], "real_cs_yoy_US": nat["real_cs_nat_yoy"].interpolate(limit=1),
                "nh_months_supply_US": nat["nh_months_supply"]}.items():
    x = s.dropna()
    x = x.loc["1991":]
    algo = rpt.Pelt(model="l2", min_size=12).fit(x.values.reshape(-1, 1))
    pen = np.log(len(x)) * x.var() * 2
    bk = algo.predict(pen=pen)[:-1]
    brk[name] = [str(x.index[i].date())[:7] for i in bk]
# CUSUM on the national proxy regression residuals (gap ~ ln A/P), tests stability of the gap-fundamentals relation
d = nat.loc["2013-01":"2026-11", ["rf_gap", "rf_active_to_pending"]].dropna()
m = sm.OLS(d["rf_gap"], sm.add_constant(np.log(d["rf_active_to_pending"]))).fit()
stat, p, _ = breaks_cusumolsresid(m.resid.values, ddof=2)
brk["cusum_gap_on_ln_active_pending"] = {"stat": float(stat), "p_value": float(p),
                                         "reading": "p<0.05 => relationship between Redfin gap and supply fundamentals is NOT stable over 2013-2026"}
# Chow-style: does the post-2023 intercept differ?
d["post2023"] = (d.index >= "2023-01-01").astype(float)
m2 = sm.OLS(d["rf_gap"], sm.add_constant(pd.concat([np.log(d["rf_active_to_pending"]), d["post2023"]], axis=1))).fit(cov_type="HAC", cov_kwds={"maxlags": 6})
brk["post2023_intercept_shift_pts"] = {"coef": float(m2.params["post2023"]), "p_value_HAC": float(m2.pvalues["post2023"])}
OUT["structural_breaks"] = brk

# ---------------- 5. Leading indicators ----------------
lead = []
tgt = nat["rf_months_supply"].diff(3)
cands = {"mort30 (3m chg)": nat["mort30"].diff(3), "new listings/pending (3m chg)": nat["rf_new_to_pending"].diff(3),
         "price-drop share (3m chg)": nat["rf_pct_active_price_drop"].diff(3), "pending cancellations % (3m chg)": nat["rf_cancel_pct_pending"].diff(3),
         "consumer sentiment (3m chg)": nat["umcsent"].diff(3), "new-home months' supply (3m chg)": nat["nh_months_supply"].diff(3),
         "Realtor.com pending ratio (3m chg)": nat["rdc_pending_ratio"].diff(3)}
for nm, x in cands.items():
    best = (None, 0)
    for k in range(1, 13):
        c = pd.concat([tgt, x.shift(k)], axis=1).dropna().corr().iloc[0, 1]
        if abs(c) > abs(best[1]):
            best = (k, c)
    dd = pd.concat([tgt, x], axis=1).dropna()
    try:
        g = grangercausalitytests(dd.values, maxlag=6)
        pmin = min(g[l][0]["ssr_ftest"][1] for l in g)
    except Exception:
        pmin = np.nan
    lead.append(dict(target="Redfin months' supply, 3-mo change (US)", indicator=nm, best_lead_months=best[0], corr_at_best_lead=best[1],
                     granger_min_p_lags1to6=pmin, n=len(dd)))
# national SAI long history
tgt2 = sai["sai_equal"].diff(6)
for nm, x in {"mort30 (6m chg)": nat["mort30"].diff(6), "unemployment (6m chg)": nat["unrate"].diff(6),
              "10y Treasury (6m chg)": nat["dgs10"].diff(6), "housing starts 1-unit (6m % chg)": nat["starts_1u"].pct_change(6) * 100}.items():
    best = (None, 0)
    for k in range(1, 19):
        c = pd.concat([tgt2, x.shift(k)], axis=1).dropna().corr().iloc[0, 1]
        if abs(c) > abs(best[1]):
            best = (k, c)
    dd = pd.concat([tgt2, x], axis=1).dropna()
    g = grangercausalitytests(dd.values, maxlag=6)
    lead.append(dict(target="SAI (equal), 6-mo change (US, 1991+)", indicator=nm, best_lead_months=best[0], corr_at_best_lead=best[1],
                     granger_min_p_lags1to6=min(g[l][0]["ssr_ftest"][1] for l in g), n=len(dd)))
lead = pd.DataFrame(lead)
lead.to_csv(DERIVED / "leading_indicators.csv", index=False)
OUT["leading_indicators"] = lead.round(3).to_dict(orient="records")

# ---------------- 6. Source reconciliation (latest values, US) ----------------
def last(s):
    s = s.dropna()
    return (float(s.iloc[-1]), str(s.index[-1].date())[:7]) if len(s) else (np.nan, None)


rec = []
for concept, items in {
    "Months' supply": [("Redfin (all homes, SA)", nat["rf_months_supply"]), ("NAR existing homes (FRED, SA)", nat["nar_ms_fred"]),
                       ("Census new homes (SA)", nat["nh_months_supply"]),
                       ("Realtor.com active/pending (not months' supply; ratio)", nat["rdc_active_to_pending"]),
                       ("Zillow inventory / sales count", nat["z_inventory"] / nat["z_sales_count"])],
    "Days on market": [("Redfin median DOM (SA)", nat["rf_dom"]), ("Realtor.com median DOM (active listings)", nat["rdc_dom"])],
    "Price YoY %": [("Case-Shiller National (SA)", nat["cs_nat_yoy"]), ("FHFA purchase-only (SA)", (nat["fhfa_po_sa"].pct_change(12) * 100)),
                    ("Zillow ZHVI", nat["z_zhvi"].pct_change(12) * 100), ("Redfin median sale price (SA)", nat["rf_median_sale_price"].pct_change(12) * 100),
                    ("Redfin RHPI repeat-sales", nat["rf_rhpi"].pct_change(12) * 100)],
    "Price-cut share %": [("Redfin share of active listings with price drop", nat["rf_pct_active_price_drop"]),
                          ("Realtor.com price-reduced share", nat["rdc_price_reduced_share"] * 100),
                          ("Zillow share of listings with price cut", nat["z_share_price_cut"] * 100)],
    "Sale-to-list %": [("Redfin (SA)", nat["rf_sale_to_list"]), ("Zillow mean sale-to-list", nat["z_sale_to_list"] * 100)],
}.items():
    for src, s in items:
        v, mth = last(s)
        rec.append(dict(concept=concept, source=src, latest=v, month=mth))
rec = pd.DataFrame(rec)
rec.to_csv(DERIVED / "source_reconciliation.csv", index=False)
OUT["reconciliation"] = rec.round(2).to_dict(orient="records")

# ---------------- 7. Robustness of the 2008 comparison ----------------
rob = []
specs = [("Census new-home months' supply", nat["nh_months_supply"], +1), ("Real Case-Shiller YoY", nat["real_cs_nat_yoy"].interpolate(limit=1), -1),
         ("NMDB 90+ dlq", nat["nmdb_90plus_dlq"], +1), ("Zillow sales count", nat["z_sales_count"].rolling(12).mean(), -1),
         ("CA C.A.R. UII", soc_s("car_months_supply", "California"), +1), ("CA C.A.R. DOM", soc_s("car_dom", "California"), +1),
         ("OC C.A.R. UII", soc_s("car_months_supply", "Orange County, CA"), +1), ("Riverside C.A.R. UII", soc_s("car_months_supply", "Riverside County, CA"), +1)]
variants = {"worst 3-mo avg 2007-07..2011-12 (pre-registered)": ("2007-07", "2011-12", 3),
            "worst single month 2007-07..2011-12": ("2007-07", "2011-12", 1),
            "calendar 2008 average": ("2008-01", "2008-12", 12),
            "same-calendar-months 2008 (Sep-Nov) average": ("2008-09", "2008-11", 3),
            "least-bad 3-mo in 2008 (harshest test for 'not worse')": ("2008-01", "2008-12", -3)}
for nm, s, dirn in specs:
    s = s.dropna()
    today = s.iloc[-3:].mean()
    for vl, (a, b, k) in variants.items():
        w = s.loc[a:b]
        if len(w) == 0:
            continue
        if k == 12:
            ref = w.mean()
        elif k < 0:
            r3 = w.rolling(3).mean().dropna()
            ref = r3.min() if dirn > 0 else r3.max()
        else:
            r3 = w.rolling(k).mean().dropna()
            ref = r3.max() if dirn > 0 else r3.min()
        rob.append(dict(metric=nm, variant=vl, today=today, ref_2008=ref, worse_today=bool(dirn * (today - ref) > 0)))
rob = pd.DataFrame(rob)
rob.to_csv(DERIVED / "robustness_2008_windows.csv", index=False)
OUT["robustness_any_worse"] = rob.groupby("metric")["worse_today"].any().to_dict()

# ---------------- 8. Lock-in distribution ----------------
lk = nat[["nmdb_rate_lt3", "nmdb_rate_3_4", "nmdb_rate_4_5", "nmdb_rate_5_6", "nmdb_rate_ge6", "nmdb_avg_rate"]].dropna().resample("QS").last()
lk.to_csv(DERIVED / "lockin_distribution.csv")
lat = lk.iloc[-1]
OUT["lockin_latest"] = {"quarter": str(lk.index[-1].date()), **{k: float(v) for k, v in lat.items()},
                        "share_below_5pct": float(lat["nmdb_rate_lt3"] + lat["nmdb_rate_3_4"] + lat["nmdb_rate_4_5"]),
                        "share_below_5pct_peak": float((lk["nmdb_rate_lt3"] + lk["nmdb_rate_3_4"] + lk["nmdb_rate_4_5"]).max()),
                        "peak_quarter": str((lk["nmdb_rate_lt3"] + lk["nmdb_rate_3_4"] + lk["nmdb_rate_4_5"]).idxmax().date())}

(DERIVED / "analysis_results.json").write_text(json.dumps(OUT, indent=1, default=str))
print(json.dumps({k: OUT[k] for k in ["event_peaks_national", "structural_breaks", "lockin_latest", "robustness_any_worse"]}, indent=1, default=str))
pd.set_option("display.width", 250)
print(pd.DataFrame(OUT["event_headline"]).to_string())
print(down.T.to_string())
print(dec.round(1).to_string())
print(lead.round(3).to_string())
print(rec.round(2).to_string())
