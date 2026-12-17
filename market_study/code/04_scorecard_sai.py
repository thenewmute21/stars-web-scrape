"""Phase 2C/2A: pre-registered 'worse for sellers than 2008' scorecard + Seller Advantage Index (SAI).

Scorecard rules are fixed in 00_premortem.md (do not edit here to change outcomes):
  today      = latest 3-month average available for each metric
  2008 window= WORST (for sellers) 3-month average within 2007-07..2011-12 (best case for H1)
  dimension holds for H1 if >= 2/3 of available metrics are worse today (supply imbalance: published gap above
  the 2008-window backcast outside the proxy's 80% band). Weighted verdict per 00_premortem.md.
NSA series are seasonally adjusted with STL (log, period 12, robust) before 3-month averaging; flagged in output.
Outputs: data/derived/scorecard_{national,socal}.csv, scorecard_verdicts.json, sai_national.parquet, sai_socal.parquet
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL

from common import CLEAN, DERIVED

warnings.filterwarnings("ignore")
W0, W1 = "2007-07-01", "2011-12-01"
WEIGHTS = {"Liquidity": 0.30, "Pricing power": 0.25, "Supply imbalance": 0.25, "Financial stress": 0.20}

nat = pd.read_parquet(DERIVED / "national_monthly.parquet")
soc = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
fred = pd.read_parquet(CLEAN / "a_fred.parquet")
nyf = pd.read_parquet(CLEAN / "a_nyfed_hhdc.parquet")
pb = json.loads((DERIVED / "proxy_backcast_results.json").read_text())


def fser(name, geo="United States"):
    d = fred[(fred.series == name) & (fred.geo == geo)].drop_duplicates("date", keep="last")
    s = d.set_index(pd.to_datetime(d["date"]))["value"].sort_index()
    return s.resample("MS").last().ffill(limit=2)


def nyser(name, geo):
    d = nyf[(nyf.series == name) & (nyf.geo == geo)].drop_duplicates("date", keep="last")
    s = d.set_index(pd.to_datetime(d["date"]))["value"].sort_index()
    return s.resample("MS").last().ffill(limit=2)


def sa(s):
    """STL seasonal adjustment (multiplicative via logs) for an NSA monthly series."""
    s = s.dropna()
    s = s.asfreq("MS").interpolate(limit=2).dropna()
    if len(s) < 48:
        return s
    pos = (s > 0).all()
    x = np.log(s) if pos else s
    r = STL(x, period=12, robust=True).fit()
    adj = x - r.seasonal
    return np.exp(adj) if pos else adj


def yoy(s, months=12):
    return (s / s.shift(months) - 1) * 100


def real_yoy(s, cpi):
    return ((s / cpi) / (s / cpi).shift(12) - 1) * 100


def soc_s(metric, geo):
    d = soc[(soc.metric == metric) & (soc.geo == geo)].set_index("date")["value"].sort_index()
    return d.asfreq("MS") if len(d) else d


def compare(s, direction, label, dim, geo, source, sa_note="", counts=True):
    """direction=+1: higher is worse for sellers; -1: lower is worse."""
    s = s.dropna()
    row = dict(geo=geo, dimension=dim, metric=label, source=source, direction="higher=worse" if direction > 0 else "lower=worse",
               adjustment=sa_note, counts_toward_verdict=counts, series_start=str(s.index.min().date()) if len(s) else None)
    if len(s) < 3:
        row.update(status="n/a: no data")
        return row
    r3 = s.rolling(3).mean()
    today = r3.iloc[-1]
    row["today_window"] = f"{s.index[-3]:%Y-%m}..{s.index[-1]:%Y-%m}"
    row["today_value"] = today
    win = r3.loc[W0:W1].dropna()
    # need >=12 of the 54 window months for a 2008 comparison
    if len(win) < 12:
        row.update(status="n/a: series starts after 2008 window" if s.index.min() > pd.Timestamp(W0) else "n/a: too little window data")
    else:
        bad = win.idxmax() if direction > 0 else win.idxmin()
        row["w2008_value"] = win.loc[bad]
        row["w2008_month_end"] = f"{bad:%Y-%m}"
        row["window_coverage"] = f"{win.index.min():%Y-%m}..{win.index.max():%Y-%m}"
        diff = direction * (today - win.loc[bad])
        sd = r3.std()
        row["diff_in_sd"] = diff / sd if sd else np.nan
        row["worse_today"] = bool(diff > 0)
        row["status"] = "worse today" if diff > 0 else "better today"
        if abs(row["diff_in_sd"]) < 0.25:
            row["status"] += " (near tie, <0.25 SD)"
    # full-history percentile (100 = worst for sellers in the series' history)
    hist = r3.dropna()
    row["pctile_worst"] = float((direction * hist <= direction * today).mean() * 100)
    # "worst since": last month (before the trailing 24 months) when the 3-mo average was at least this bad
    early = hist.loc[: hist.index[-1] - pd.DateOffset(months=24)]
    worse_before = early[direction * early >= direction * today]
    row["worst_since"] = (f"{worse_before.index.max():%Y-%m}" if len(worse_before)
                          else f"worst in series history (series from {hist.index.min():%Y-%m}; trailing 24m excluded)")
    row["hist_worst_value"] = float(hist.max() if direction > 0 else hist.min())
    row["hist_worst_month"] = f"{(hist.idxmax() if direction > 0 else hist.idxmin()):%Y-%m}"
    return row


def verdict(rows):
    df = pd.DataFrame(rows)
    out = {}
    covered = 0.0
    for dim, w in WEIGHTS.items():
        d = df[(df.dimension == dim) & (df.counts_toward_verdict) & df.get("worse_today", pd.Series(dtype=object)).notna()]
        n = len(d)
        k = int(d["worse_today"].sum()) if n else 0
        if dim == "Supply imbalance":
            sup = df[(df.dimension == dim) & (df.metric.str.contains("pre-registered"))]
            if len(sup) and sup["worse_today"].notna().any():
                holds = bool(sup["worse_today"].any())
                conf = sup["confidence"].iloc[0] if "confidence" in sup else "low"
                out[dim] = dict(weight=w, metrics_compared=int(sup["worse_today"].notna().sum()), worse=int(sup["worse_today"].sum()),
                                h1_holds=holds, confidence=conf)
                covered += w
            else:
                out[dim] = dict(weight=w, metrics_compared=0, worse=0, h1_holds=None, confidence="n/a")
            continue
        if n == 0:
            out[dim] = dict(weight=w, metrics_compared=0, worse=0, h1_holds=None, confidence="n/a")
            continue
        covered += w
        holds = k / n >= 2 / 3
        frac = k / n
        conf = "high" if (frac == 1 or frac == 0) and n >= 2 else ("moderate" if n >= 2 else "low")
        out[dim] = dict(weight=w, metrics_compared=n, worse=k, h1_holds=bool(holds), confidence=conf)
    w_worse = sum(v["weight"] for v in out.values() if v["h1_holds"])
    w_worse_conf = sum(v["weight"] for v in out.values() if v["h1_holds"] and v["confidence"] in ("moderate", "high"))
    n_worse = sum(1 for v in out.values() if v["h1_holds"])
    if covered < 0.5:
        v = "Inconclusive"
    elif w_worse_conf > 0.5:
        v = "Proved"
    elif n_worse >= 1:
        v = "Partially proved"
    else:
        v = "Disproved"
    # falsification clause
    def get(pat):
        m = df[df.metric.str.contains(pat, regex=True) & df.get("worse_today", pd.Series(dtype=object)).notna()]
        return m["worse_today"].tolist()
    return dict(dimensions=out, weight_covered=covered, weight_worse=w_worse, verdict=v), df


# ======================= NATIONAL =======================
cpi = nat["cpi"]
rows = []
G = "United States"
rows.append(compare(nat["nh_months_supply"], +1, "Months' supply — new homes (Census, SA)", "Liquidity", G, "Census NRS via FRED MSACSR"))
rows.append(compare(nat["nh_median_months_for_sale"], +1, "Median months on market — new homes sold (Census)", "Liquidity", G, "Census NRS"))
rows.append(compare(nat["nh_sales_saar"], -1, "New-home sales, SAAR (Census)", "Liquidity", G, "Census NRS via FRED HSN1F"))
rows.append(compare(sa(nat["z_sales_count"]), -1, "Existing-home sales count (Zillow, STL-SA)", "Liquidity", G, "Zillow sales count (raw, all homes)", "STL SA; series starts 2008-02"))
fpath = CLEAN / "f_nar_history.parquet"
NAR_DISTRESS = None
if fpath.exists():
    f = pd.read_parquet(fpath)
    f = f[f.freq == "M"]
    f["date"] = pd.to_datetime(f["date"]).dt.to_period("M").dt.to_timestamp()
    cn = pd.read_parquet(CLEAN / "c_nar_monthly.parquet")
    cn = cn[cn.geo == "United States"]
    cn["date"] = pd.to_datetime(cn["date"]).dt.to_period("M").dt.to_timestamp()

    def nar(fs, cs, fred_col=None):
        parts = [f[f.series == fs].groupby("date").value.last(), cn[cn.series == cs].groupby("date").value.last()]
        if fred_col:
            parts.append(nat[fred_col].dropna())
        return pd.concat(parts).groupby(level=0).last().sort_index()

    rows.append(compare(nar("nar_months_supply", "nar_months_supply", "nar_ms_fred"), +1,
                        "Months' supply — existing homes (NAR; 2006-12 from quoted releases)", "Liquidity", G,
                        "NAR via Calculated Risk/press releases (2006-12, 71 of 84 months); NAR/FRED 2025-26",
                        "pre-Dec-2011 NAR inventory not re-benchmarked (~14% high)"))
    rows.append(compare(nar("nar_sales_saar", "nar_sales_saar", "nar_sales_saar_fred"), -1,
                        "Existing-home sales SAAR (NAR)", "Liquidity", G, "NAR via Trading Economics archive (1999-2012); NAR/FRED 2025-26"))
    NAR_DISTRESS = nar("nar_distressed_share", "nar_rci_distressed_share")
rows.append(compare(nat["real_cs_nat_yoy"].interpolate(limit=1), -1, "Real home-price YoY — Case-Shiller National (CPI-deflated)", "Pricing power", G, "S&P CoreLogic Case-Shiller via FRED; BLS CPI-U", "Oct-2025 CPI interpolated"))
rows.append(compare(real_yoy(nat["real_fhfa_po"] * nat["cpi"] / 100, nat["cpi"].interpolate(limit=1)), -1, "Real home-price YoY — FHFA purchase-only (CPI-deflated)", "Pricing power", G, "FHFA HPI PO SA; BLS CPI-U"))
rows.append(compare(real_yoy(nat["z_zhvi"], nat["cpi"].interpolate(limit=1)), -1, "Real home-value YoY — Zillow ZHVI (CPI-deflated)", "Pricing power", G, "Zillow ZHVI; BLS CPI-U"))
rows.append(compare(nat["rf_sale_to_list"], -1, "Sale-to-list ratio (Redfin)", "Pricing power", G, "Redfin Data Center"))
rows.append(compare(nat["rf_pct_active_price_drop"], +1, "Share of active listings with a price drop (Redfin)", "Pricing power", G, "Redfin Data Center"))

# Supply imbalance: pre-registered = published gap vs 2008-window backcast (new-home months' supply proxy), 80% band
nh = pb["national"]["newhome_months_supply"]
bands = []
for form in ("log", "linear", "inverse"):
    p = pd.read_csv(DERIVED / f"backcast_gap_national_newhome_{form}.csv", index_col=0, parse_dates=True)
    p = p.drop(columns="form")
    w = p.loc[W0:W1].rolling(3).mean()
    m = w["mean"].idxmax()
    bands.append(dict(form=form, month=m, mean=w.loc[m, "mean"], hi80=w.loc[m, "hi80"], lo80=w.loc[m, "lo80"],
                      latest_fit=p["mean"].dropna().rolling(3).mean().iloc[-1]))
bdf = pd.DataFrame(bands)
pub = nat["rf_gap"].dropna().rolling(3).mean().iloc[-1]
hi = bdf["hi80"].max()
rows.append(dict(geo=G, dimension="Supply imbalance", metric="Sellers-vs-buyers gap: published today vs 2008-window backcast (pre-registered)",
                 source="Redfin buyers/sellers (published) vs proxy on Census new-home months' supply", direction="higher=worse",
                 counts_toward_verdict=True, today_value=pub, today_window="2026-09..2026-11",
                 w2008_value=float(bdf["mean"].mean()), w2008_month_end=str(bdf["month"].iloc[0].date())[:7],
                 w2008_hi80=float(hi), worse_today=bool(pub > hi), confidence="low",
                 status=("worse today (outside 80% band)" if pub > hi else "not distinguishable (inside 80% band)") +
                 f"; proxy R²≈{nh['fits']['log']['r2']:.2f}, model under-fits 2025-26 by ~30-40 pts (drift)"))
rows.append(dict(geo=G, dimension="Supply imbalance", metric="Proxy-implied gap, like-for-like (model today vs model 2008 window) — robustness",
                 source="Proxy on Census new-home months' supply", direction="higher=worse", counts_toward_verdict=False,
                 today_value=float(bdf["latest_fit"].mean()), w2008_value=float(bdf["mean"].mean()),
                 worse_today=bool(bdf["latest_fit"].mean() > bdf["mean"].mean()),
                 status="worse today" if bdf["latest_fit"].mean() > bdf["mean"].mean() else "better today"))
# Robustness: same test with the existing-home proxy (NAR months' supply bridged to Redfin months' supply).
# Not scored: it became available only after the scored metric was fixed, and most of its 2008 points extrapolate.
_nb_path = DERIVED / "backcast_gap_national.csv"
if _nb_path.exists():
    nb = pd.read_csv(_nb_path, index_col=0, parse_dates=True)
    w = nb.loc[W0:W1, ["mean", "lo80", "hi80"]].rolling(3).mean()
    m = w["mean"].idxmax()
    rows.append(dict(geo=G, dimension="Supply imbalance",
                     metric="Sellers-vs-buyers gap: published today vs 2008-window backcast on NAR existing-home months' supply — robustness",
                     source="Redfin buyers/sellers (published) vs proxy on NAR months' supply bridged to Redfin months' supply",
                     direction="higher=worse", counts_toward_verdict=False, today_value=pub, today_window="2026-09..2026-11",
                     w2008_value=float(w.loc[m, "mean"]), w2008_month_end=str(m.date())[:7], w2008_hi80=float(w.loc[m, "hi80"]),
                     worse_today=bool(pub > w.loc[m, "hi80"]), confidence="low",
                     status=("worse today (outside 80% band)" if pub > w.loc[m, "hi80"] else "not distinguishable (inside 80% band)") +
                     f"; 80% band {w.loc[m, 'lo80']:.0f}–{w.loc[m, 'hi80']:.0f}; "
                     f"{nb.loc[W0:W1, 'extrapolated'].mean():.0%} of window months extrapolate beyond the 2013-26 fit range"))
rows.append(compare(fser("fred_homeowner_vacancy_rate"), +1, "Homeowner vacancy rate (Census HVS) — context", "Supply imbalance", G, "Census HVS via FRED RHVRUSQ156N", "quarterly", counts=False))
rows.append(compare(nat["nh_for_sale"], +1, "New homes for sale, count (Census) — context", "Supply imbalance", G, "Census NRS", counts=False))

rows.append(compare(nat["nmdb_90plus_dlq"], +1, "Mortgages 90+ days delinquent (NMDB, % of loans)", "Financial stress", G, "FHFA/CFPB NMDB", "quarterly"))
rows.append(compare(nat["nmdb_in_foreclosure"], +1, "Mortgages in foreclosure (NMDB, % of loans)", "Financial stress", G, "FHFA/CFPB NMDB", "quarterly"))
rows.append(compare(nat["nyfed_new_foreclosures_q"], +1, "New foreclosures (NY Fed CCP, thousands/quarter)", "Financial stress", G, "NY Fed HHDC", "quarterly"))
rows.append(compare(fser("fred_delinq_sfr_mort_banks"), +1, "SFR mortgage delinquency at banks (Fed Board, %)", "Financial stress", G, "Federal Reserve via FRED DRSFRMACBS", "quarterly"))
if NAR_DISTRESS is not None:
    rows.append(compare(NAR_DISTRESS, +1, "Distressed share of existing-home sales (NAR REALTORS Confidence Index, %)", "Financial stress", G,
                        "NAR RCI via quoted releases (2008-12, 30 months) and NAR 2025-26", "sparse monthly points"))
rows.append(compare(nat["nmdb_neg_equity"], +1, "Negative-equity share (NMDB, from 2013)", "Financial stress", G, "FHFA/CFPB NMDB", "quarterly"))
rows.append(compare(nat["unrate"], +1, "Unemployment rate — context", "Financial stress", G, "BLS via FRED UNRATE", counts=False))
rows.append(compare(nat["mort30"], +1, "30-yr mortgage rate (Freddie Mac PMMS) — context", "Affordability (context)", G, "Freddie Mac PMMS", counts=False))
v_nat, sc_nat = verdict(rows)
sc_nat.to_csv(DERIVED / "scorecard_national.csv", index=False)

# ======================= SOCAL =======================
srows = []
MAPM = {"Los Angeles County, CA": "Los Angeles, CA metro area", "Orange County, CA": "Anaheim, CA metro area",
        "San Diego County, CA": "San Diego, CA metro area", "Riverside County, CA": "Riverside, CA metro area",
        "San Bernardino County, CA": "Riverside, CA metro area"}
mb = pd.read_csv(DERIVED / "backcast_gap_socal_metros_by_form.csv", index_col=0, parse_dates=True)
bs = pd.read_parquet(CLEAN / "b_redfin_buyers_sellers.parquet")
ca_dlq = nyser("nyfed_pct_mort_bal_90plus_state", "California")
ca_fc = nyser("nyfed_pct_consumers_new_foreclosure_state", "California")
socal_geos = ["Southern California (C.A.R. region)", "Los Angeles County, CA", "Orange County, CA", "San Diego County, CA",
              "Riverside County, CA", "San Bernardino County, CA", "Ventura County, CA", "California"]
verdicts_soc = {}
for g in socal_geos:
    r = []
    ms = soc_s("car_months_supply", g)
    if len(ms):
        r.append(compare(sa(ms), +1, "Months' supply — C.A.R. Unsold Inventory Index (STL-SA)", "Liquidity", g, "C.A.R. monthly sales & price reports", "STL SA"))
    r.append(compare(sa(soc_s("car_dom", g)), +1, "Median days on market — C.A.R. (STL-SA)", "Liquidity", g, "C.A.R.", "STL SA"))
    r.append(compare(soc_s("car_sales_yoy", g), -1, "Closed sales YoY % — C.A.R.", "Liquidity", g, "C.A.R."))
    if g == "California":
        r.append(compare(soc_s("car_sales_saar", g), -1, "Existing SFR sales SAAR — C.A.R.", "Liquidity", g, "C.A.R."))
    med = soc_s("car_median_price", g)
    r.append(compare(real_yoy(med.rolling(3).mean(), nat["cpi"].interpolate(limit=1).reindex(med.index)), -1,
                     "Real median SFR price YoY — C.A.R. (3-mo avg, US CPI-deflated)", "Pricing power", g, "C.A.R.; BLS CPI-U (US; LA CPI ends 2017)"))
    zh = soc_s("z_zhvi", g)
    if len(zh):
        r.append(compare(real_yoy(zh, nat["cpi"].interpolate(limit=1).reindex(zh.index)), -1, "Real home-value YoY — Zillow ZHVI", "Pricing power", g, "Zillow ZHVI; BLS CPI-U"))
    if g == "California":
        r.append(compare(soc_s("car_sale_to_list", g), -1, "Sale-to-list ratio — C.A.R.", "Pricing power", g, "C.A.R."))
        r.append(compare(soc_s("car_price_reduced_share", g), +1, "Share of listings with price reduction — C.A.R.", "Pricing power", g, "C.A.R.", "window coverage from 2010-01 only"))
    else:
        r.append(compare(soc_s("rf_sale_to_list", g), -1, "Sale-to-list ratio — Redfin (NSA)", "Pricing power", g, "Redfin"))
    # supply imbalance
    metro = MAPM.get(g)
    if metro:
        sub = mb[mb.metro == metro]
        g_pub = bs[(bs.geo == metro) & (bs.series == "rf_bs_seller_buyer_pct_difference")].set_index("date")["value"].sort_index()
        pub3 = g_pub.rolling(3).mean().iloc[-1]
        res = []
        for form in ("log", "linear", "inverse"):
            p = sub[sub.form == form][["mean", "hi80", "lo80"]].loc[W0:W1].rolling(3).mean()
            m = p["mean"].idxmax()
            latest_fit = sub[sub.form == form]["mean"].dropna().rolling(3).mean().iloc[-1]
            res.append(dict(form=form, m=m, mean=p.loc[m, "mean"], hi80=p.loc[m, "hi80"], lo80=p.loc[m, "lo80"], fit_today=latest_fit))
        rd = pd.DataFrame(res).set_index("form")
        cons = rd.loc["inverse"]  # most conservative (lowest) 2008 estimate
        r.append(dict(geo=g, dimension="Supply imbalance", metric=f"Sellers-vs-buyers gap: published today ({metro}) vs 2008-window backcast (pre-registered)",
                      source="Redfin (published) vs proxy on C.A.R. county UII", direction="higher=worse", counts_toward_verdict=True,
                      today_value=pub3, today_window=f"{g_pub.index[-3]:%Y-%m}..{g_pub.index[-1]:%Y-%m}",
                      w2008_value=float(cons["mean"]), w2008_month_end=f"{cons['m']:%Y-%m}", w2008_hi80=float(cons["hi80"]),
                      w2008_all_forms=json.dumps({k: round(float(v), 1) for k, v in rd["mean"].items()}),
                      worse_today=bool(pub3 > cons["hi80"]), confidence="low",
                      status=("worse today (outside 80% band)" if pub3 > cons["hi80"] else
                              ("inside 80% band of most conservative backcast" if pub3 > cons["lo80"] else "better today (below 80% band)"))))
        r.append(dict(geo=g, dimension="Supply imbalance", metric="Proxy-implied gap, like-for-like (model today vs model 2008 window) — robustness",
                      source="Proxy on C.A.R. county UII (inverse form)", direction="higher=worse", counts_toward_verdict=False,
                      today_value=float(cons["fit_today"]), w2008_value=float(cons["mean"]), worse_today=bool(cons["fit_today"] > cons["mean"]),
                      status="worse today" if cons["fit_today"] > cons["mean"] else "better today"))
    # financial stress (state-level proxies for all SoCal geos)
    r.append(compare(ca_dlq, +1, "Mortgage balances 90+ days delinquent — California (NY Fed CCP, %)", "Financial stress", g, "NY Fed HHDC state data", "state-level proxy, quarterly"))
    r.append(compare(ca_fc, +1, "Consumers with new foreclosure — California (NY Fed CCP, %)", "Financial stress", g, "NY Fed HHDC state data", "state-level proxy, quarterly"))
    r.append(compare(soc_s("unrate", g), +1, "Unemployment rate — context", "Financial stress", g, "BLS LAUS via FRED", counts=False))
    hai = soc_s("car_hai", g)
    if len(hai):
        r.append(compare(hai, -1, "Housing Affordability Index (C.A.R.) — context", "Affordability (context)", g, "C.A.R. HAI (quarterly)", counts=False))
    v, df = verdict(r)
    verdicts_soc[g] = v
    srows.append(df)
sc_soc = pd.concat(srows, ignore_index=True)
sc_soc.to_csv(DERIVED / "scorecard_socal.csv", index=False)


# ---------- falsification clause ----------
def falsify(df):
    def worse(p):
        m = df[df.metric.str.contains(p, regex=True) & df["worse_today"].notna()]
        return None if m.empty else bool(m["worse_today"].any())
    ms, dom, dis = worse("Months' supply"), worse("days on market|months on market"), worse("foreclosure|delinquent")
    return dict(months_supply_worse=ms, dom_worse=dom, distress_worse=dis,
                h1_falsified=(ms is False and dom is False and dis is False))


v_nat["falsification"] = falsify(sc_nat)
for g in socal_geos:
    verdicts_soc[g]["falsification"] = falsify(sc_soc[sc_soc.geo == g])
(DERIVED / "scorecard_verdicts.json").write_text(json.dumps({"national": v_nat, "socal": verdicts_soc}, indent=1, default=str))


# ======================= SAI =======================
def z(s, ref=None):
    ref = s if ref is None else ref
    return (s - ref.mean()) / ref.std()


def build_sai(lenses: dict[str, list[pd.Series]], start, distress=None):
    L = {}
    for name, comps in lenses.items():
        zz = pd.concat([z(c.loc[start:]) for c in comps], axis=1)
        L[name] = zz.mean(axis=1, skipna=True).where(zz.notna().sum(axis=1) >= max(1, len(comps) // 2))
    L = pd.DataFrame(L).loc[start:]
    out = L.copy()
    core = L.dropna()
    out["sai_equal"] = L.mean(axis=1, skipna=False)
    # PCA weights from the correlation matrix of lens scores (PC1, sign so loadings sum positive)
    zc = (core - core.mean()) / core.std()
    vals, vecs = np.linalg.eigh(np.corrcoef(zc.T.values))
    w = vecs[:, -1]
    w = w if w.sum() > 0 else -w
    w = w / w.sum()
    out["sai_pca"] = ((L - core.mean()) / core.std()) @ w
    out["sai_rank"] = (L.rank(pct=True).mean(axis=1, skipna=False) - 0.5) * 100
    if distress is not None:
        dz = pd.concat([z(c.loc[start:]) for c in distress], axis=1).mean(axis=1)
        out["lens_distress"] = dz
        out["sai_equal_with_distress"] = pd.concat([L, dz.rename("d")], axis=1).mean(axis=1, skipna=False)
    pca_w = dict(zip(L.columns, np.round(w, 3)))
    return out, pca_w, float(vals[-1] / vals.sum())


ahe_nom = fser("fred_median_weekly_earnings_real") * nat["cpi"] / nat["cpi"].loc["1982-01":"1984-12"].mean()
r = nat["mort30"] / 1200
annuity = r / (1 - (1 + r) ** -360)
pti = (nat["cs_nat_sa"] * annuity / ahe_nom).rename("pti")
nat["pti_index"] = pti
lens_nat = {
    "supply_demand": [-nat["nh_months_supply"], -fser("fred_homeowner_vacancy_rate")],
    "speed_liquidity": [-nat["nh_median_months_for_sale"], np.log(nat["nh_sales_saar"])],
    "pricing": [nat["real_cs_nat_yoy"].interpolate(limit=1), nat["cs_nat_yoy"]],
    "affordability": [-nat["mort30"], -pti],
}
distress_nat = [-fser("fred_delinq_sfr_mort_banks")]
sai_nat, w_nat, ev_nat = build_sai(lens_nat, "1991-01-01", distress_nat)
# extended (2012+) with Redfin components
lens_ext = {
    "supply_demand": lens_nat["supply_demand"] + [-nat["rf_months_supply"], -np.log(nat["rf_active_to_pending"]), -nat["rf_new_to_pending"]],
    "speed_liquidity": lens_nat["speed_liquidity"] + [-nat["rf_dom"], np.log(nat["rf_sold"])],
    "pricing": lens_nat["pricing"] + [nat["rf_sale_to_list"], -nat["rf_pct_active_price_drop"], nat["rf_share_above_list"]],
    "affordability": lens_nat["affordability"],
}
sai_ext, w_ext, ev_ext = build_sai(lens_ext, "2012-02-01", [-nat["nmdb_90plus_dlq"], -nat["nyfed_new_foreclosures_q"]])
sai_nat.to_parquet(DERIVED / "sai_national.parquet")
sai_ext.to_parquet(DERIVED / "sai_national_extended_2012.parquet")


def sai_summary(s, label):
    s = s.dropna()
    t = s.iloc[-3:].mean()
    w = s.rolling(3).mean().loc[W0:W1]
    return dict(series=label, latest_month=str(s.index[-1].date()), today_3mo=float(t), w2008_min_3mo=float(w.min()) if len(w.dropna()) else None,
                w2008_min_month=str(w.idxmin().date()) if len(w.dropna()) else None,
                pctile_from_bottom=float((s <= t).mean() * 100), min_ever=float(s.min()), min_ever_month=str(s.idxmin().date()),
                today_below_2008=bool(t < w.min()) if len(w.dropna()) else None)


sai_res = {"national": {k: sai_summary(sai_nat[k], k) for k in ["sai_equal", "sai_pca", "sai_rank", "sai_equal_with_distress"]},
           "national_lenses": {k: sai_summary(sai_nat[k], k) for k in ["supply_demand", "speed_liquidity", "pricing", "affordability", "lens_distress"]},
           "national_pca_weights": w_nat, "national_pca_var_explained": ev_nat,
           "national_extended_2012": {k: sai_summary(sai_ext[k], k) for k in ["sai_equal", "sai_pca", "sai_rank"]},
           "national_extended_pca_weights": w_ext}

# SoCal SAI per county
soc_sai = []
for g in ["Los Angeles County, CA", "Orange County, CA", "San Diego County, CA", "Riverside County, CA", "San Bernardino County, CA",
          "Ventura County, CA", "California"]:
    med = soc_s("car_median_price", g)
    lens = {
        "supply_demand": [-sa(soc_s("car_months_supply", g))],
        "speed_liquidity": [-sa(soc_s("car_dom", g)), soc_s("car_sales_yoy", g)],
        "pricing": [real_yoy(med.rolling(3).mean(), nat["cpi"].interpolate(limit=1).reindex(med.index))],
        "affordability": [soc_s("car_hai", g).resample("MS").last().ffill(limit=2), -nat["mort30"]],
    }
    start = max([c.dropna().index.min() for c in lens["supply_demand"]] + [pd.Timestamp("1992-01-01")])
    o, w, ev = build_sai(lens, start)
    o["geo"] = g
    soc_sai.append(o)
    sai_res.setdefault("socal", {})[g] = {k: sai_summary(o[k], k) for k in ["sai_equal", "sai_pca", "sai_rank", "supply_demand", "speed_liquidity", "pricing", "affordability"]}
    sai_res["socal"][g]["pca_weights"] = w
pd.concat(soc_sai).reset_index().rename(columns={"index": "date"}).to_parquet(DERIVED / "sai_socal.parquet")
(DERIVED / "sai_results.json").write_text(json.dumps(sai_res, indent=1, default=str))

pd.set_option("display.width", 250, "display.max_colwidth", 70)
cols = ["dimension", "metric", "today_value", "w2008_value", "w2008_month_end", "status", "pctile_worst", "worst_since"]
print(sc_nat[cols].round(2).to_string())
print(json.dumps(v_nat, indent=1, default=str))
for g in socal_geos:
    print("\n==", g, verdicts_soc[g]["verdict"], {k: (v["worse"], v["metrics_compared"], v["h1_holds"]) for k, v in verdicts_soc[g]["dimensions"].items()},
          verdicts_soc[g]["falsification"])
print(sc_soc[sc_soc.geo == "Southern California (C.A.R. region)"][cols].round(2).to_string())
print(sc_soc[sc_soc.geo == "Orange County, CA"][cols].round(2).to_string())
print(json.dumps({k: sai_res[k] for k in ["national", "national_lenses", "national_pca_weights", "national_extended_2012"]}, indent=1))
for g, v in sai_res["socal"].items():
    print(g, {k: (round(v[k]["today_3mo"], 2), round(v[k]["w2008_min_3mo"] or np.nan, 2), round(v[k]["pctile_from_bottom"], 1)) for k in ["sai_equal", "sai_pca", "sai_rank"]})
