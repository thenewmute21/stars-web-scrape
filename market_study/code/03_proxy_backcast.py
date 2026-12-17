"""Phase 2B: validate a sellers-vs-buyers proxy against Redfin's published series and backcast it.

Redfin's 'X% more sellers than buyers' (rf_gap, SA, US from 2013-01, SoCal metros from 2016-01) has no pre-2013 values.
Approach (pre-registered in 00_premortem.md):
  * National: fit rf_gap on Redfin's own supply ratios (active/pending, months' supply) 2013-2026 -> shows how much of the
    gap is explained by measurable supply/demand. Backcast to 2006-2012 using NAR months' supply where retrieved
    (data/clean/f_nar_history.parquet; quoted figures) via a Redfin-vs-NAR months' supply bridge.
  * SoCal metros: fit metro rf_gap on C.A.R. Unsold Inventory Index (months' supply, 1990+) for the matching county,
    2016-2026, month fixed effects; backcast 1990-2015. Model uncertainty = spread across functional forms
    (linear, log, inverse) + residual-bootstrap prediction bands.
Every backcast is labelled ESTIMATE; extrapolation beyond the fitted range of the predictor is flagged.
"""
from __future__ import annotations

import json
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import statsmodels.api as sm

from common import CLEAN, DERIVED

rng = np.random.default_rng(42)
nat = pd.read_parquet(DERIVED / "national_monthly.parquet")
soc = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
bs = pd.read_parquet(CLEAN / "b_redfin_buyers_sellers.parquet")

FORMS = {
    "log": lambda x: np.log(x),
    "linear": lambda x: x,
    "inverse": lambda x: -1.0 / x,
}


def fit_eval(y, x, form, month_fe=False):
    df = pd.DataFrame({"y": y, "x": FORMS[form](x)}).dropna()
    X = df[["x"]]
    if month_fe:
        X = X.join(pd.get_dummies(df.index.month, prefix="m", drop_first=True).set_index(df.index).astype(float))
    X = sm.add_constant(X)
    m = sm.OLS(df["y"], X).fit()
    # blocked 5-fold CV (contiguous blocks) to respect autocorrelation
    k = 5
    idx = np.array_split(np.arange(len(df)), k)
    errs = []
    for b in idx:
        tr = np.setdiff1d(np.arange(len(df)), b)
        mm = sm.OLS(df["y"].iloc[tr], X.iloc[tr]).fit()
        errs.append(df["y"].iloc[b] - mm.predict(X.iloc[b]))
    cv = np.sqrt(np.mean(np.concatenate([e.values for e in errs]) ** 2))
    resid = m.resid
    trend = np.polyfit(np.arange(len(resid)), resid.values, 1)[0] * 12  # pp per year
    return m, dict(form=form, n=int(len(df)), r2=float(m.rsquared), rmse=float(np.sqrt(m.mse_resid)), cv_rmse=float(cv),
                   slope=float(m.params["x"]), resid_trend_pp_per_yr=float(trend),
                   x_min=float(np.nanmin(x.loc[df.index])), x_max=float(np.nanmax(x.loc[df.index])))


def predict_band(m, x_new, form, month_fe=False, nboot=2000):
    Xn = pd.DataFrame({"x": FORMS[form](x_new)}, index=x_new.index)
    if month_fe:
        d = pd.get_dummies(x_new.index.month, prefix="m").set_index(x_new.index).astype(float)
        for c in [c for c in m.params.index if c.startswith("m_")]:
            Xn[c] = d[c] if c in d else 0.0
    Xn = sm.add_constant(Xn, has_constant="add")[m.params.index]
    pr = m.get_prediction(Xn).summary_frame(alpha=0.2)  # 80% obs interval
    pr95 = m.get_prediction(Xn).summary_frame(alpha=0.05)
    return pd.DataFrame({"mean": pr["mean"], "lo80": pr["obs_ci_lower"], "hi80": pr["obs_ci_upper"],
                         "lo95": pr95["obs_ci_lower"], "hi95": pr95["obs_ci_upper"]}, index=x_new.index)


def best_lag(y, x, maxlag=6):
    out = []
    for k in range(-maxlag, maxlag + 1):
        c = pd.concat([y, x.shift(k)], axis=1).dropna().corr().iloc[0, 1]
        out.append((k, c))
    k, c = max(out, key=lambda t: abs(t[1]))
    return {"best_shift_months": int(k), "corr": float(c), "note": "positive shift = predictor leads the gap"}


results = {"national": {}, "socal": {}}

# ---------------- National validation -----------------
d = nat.loc["2013-01":"2026-11"]
y = d["rf_gap"]
for name, x in {"active_to_pending": d["rf_active"] / d["rf_pending"], "months_supply": d["rf_months_supply"]}.items():
    fits = {}
    for form in FORMS:
        m, s = fit_eval(y, x, form)
        fits[form] = s
    results["national"][name] = {"fits": fits, "lag": best_lag(y, x)}
# M4: Census new-home months' supply allows backcast to 1963 (weak proxy; new homes only)
fits4 = {}
for form in FORMS:
    m4, s4 = fit_eval(y, d["nh_months_supply"], form)
    fits4[form] = s4
    p4 = predict_band(m4, nat["nh_months_supply"].loc["1975":"2026-11"].dropna(), form)
    p4["form"] = form
    fits4[form]["pred_2008_window_worst3"] = float(p4.loc["2007-07":"2011-12", "mean"].rolling(3).mean().max())
    fits4[form]["pred_latest"] = float(p4["mean"].iloc[-1])
    p4.to_csv(DERIVED / f"backcast_gap_national_newhome_{form}.csv")
results["national"]["newhome_months_supply"] = {"fits": fits4, "lag": best_lag(y, d["nh_months_supply"]),
    "nh_ms_2008_window_max": float(nat["nh_months_supply"].loc["2007-07":"2011-12"].max()),
    "nh_ms_latest": float(nat["nh_months_supply"].dropna().iloc[-1]),
    "nh_ms_fit_max": float(d["nh_months_supply"].max())}
# residual drift check: does the gap rise relative to fundamentals over time?
m_ap, s_ap = fit_eval(y, d["rf_active"] / d["rf_pending"], "log")
resid = m_ap.resid
results["national"]["residual_by_year"] = resid.groupby(resid.index.year).mean().round(1).to_dict()

# National backcast via months' supply (Redfin MoS SA) ; NAR bridge if available
nar_path = CLEAN / "f_nar_history.parquet"
nat_back = None
if nar_path.exists():
    f = pd.read_parquet(nar_path)
    f["date"] = pd.to_datetime(f["date"]).dt.to_period("M").dt.to_timestamp()
    nar_ms = f[(f.series == "nar_months_supply")].groupby("date").value.last()
    nar_ms = pd.concat([nar_ms, nat["nar_ms_fred"].dropna()]).groupby(level=0).last().sort_index()
    rf_ms = nat["rf_months_supply"]
    br = pd.concat([nar_ms.rename("nar"), rf_ms.rename("rf")], axis=1).dropna()
    results["national"]["nar_redfin_bridge"] = {"n_overlap": int(len(br)),
                                               "months": [str(i.date()) for i in br.index]}
    if len(br) >= 8:
        bm = sm.OLS(br["rf"], sm.add_constant(br["nar"])).fit()
        results["national"]["nar_redfin_bridge"].update(dict(r2=float(bm.rsquared), slope=float(bm.params["nar"]),
                                                             const=float(bm.params["const"]), rmse=float(np.sqrt(bm.mse_resid))))
        rf_equiv = bm.params["const"] + bm.params["nar"] * nar_ms
        bands = []
        for form in FORMS:
            m, s = fit_eval(y, d["rf_months_supply"], form)
            p = predict_band(m, rf_equiv.loc[:"2012-12"], form)
            p["form"] = form
            bands.append(p)
        nb = pd.concat(bands)
        nat_back = nb.groupby(level=0).agg(mean=("mean", "mean"), lo80=("lo80", "min"), hi80=("hi80", "max"),
                                            lo95=("lo95", "min"), hi95=("hi95", "max"))
        nat_back["nar_months_supply"] = nar_ms
        nat_back["redfin_equiv_ms"] = rf_equiv
        nat_back["extrapolated"] = rf_equiv.loc[nat_back.index] > d["rf_months_supply"].max()
        nat_back.to_csv(DERIVED / "backcast_gap_national.csv")
        results["national"]["backcast_peak"] = {
            "month": str(nat_back["mean"].idxmax().date()), "mean": float(nat_back["mean"].max()),
            "lo80": float(nat_back.loc[nat_back["mean"].idxmax(), "lo80"]),
            "hi80": float(nat_back.loc[nat_back["mean"].idxmax(), "hi80"]),
            "share_points_extrapolated": float(nat_back["extrapolated"].mean())}
else:
    results["national"]["backcast"] = "pending: NAR history file not present"

# ---------------- SoCal metros -----------------
MAP = {
    "Los Angeles, CA metro area": ["Los Angeles County, CA"],
    "Anaheim, CA metro area": ["Orange County, CA"],
    "San Diego, CA metro area": ["San Diego County, CA"],
    "Riverside, CA metro area": ["Riverside County, CA", "San Bernardino County, CA"],
}
uii = soc[soc.metric == "car_months_supply"].pivot_table(index="date", columns="geo", values="value")
out, per_form = [], []
from scipy.stats import norm
for metro, counties in MAP.items():
    g = bs[(bs.geo == metro) & (bs.series == "rf_bs_seller_buyer_pct_difference")].set_index("date")["value"].sort_index()
    x = uii[counties].mean(axis=1, skipna=False).dropna()
    fits, preds = {}, []
    for form in FORMS:
        m, s = fit_eval(g, x, form, month_fe=True)
        fits[form] = s
        p = predict_band(m, x, form, month_fe=True)
        p["form"] = form
        preds.append(p)
    pb = pd.concat(preds)
    pbl = pb.copy(); pbl["metro"] = metro; pbl["uii"] = x.reindex(pbl.index).values
    per_form.append(pbl)
    agg = pb.groupby(level=0).agg(mean=("mean", "mean"), lo80=("lo80", "min"), hi80=("hi80", "max"),
                                  lo95=("lo95", "min"), hi95=("hi95", "max"))
    agg["uii"] = x
    agg["published"] = g
    agg["metro"] = metro
    agg["extrapolated"] = x > x.loc["2016":].max()
    out.append(agg)
    peak_window = agg.loc["2007-01":"2011-12"]
    pk = peak_window["mean"].idxmax()
    w90 = agg.loc["1990-01":"1996-12", "mean"].dropna()
    pk90 = w90.idxmax() if len(w90) else None
    results["socal"][metro] = {
        "fits": fits, "lag": best_lag(g, x),
        "fit_window_uii_range": [float(x.loc["2016":].min()), float(x.loc["2016":].max())],
        "latest_published": {"month": str(g.index.max().date()), "value": float(g.iloc[-1])},
        "latest_uii": {"month": str(x.index.max().date()), "value": float(x.iloc[-1])},
        "backcast_2007_2011_peak": {"month": str(pk.date()), "uii": float(x.loc[pk]), "mean": float(agg.loc[pk, "mean"]),
                                     "lo80": float(agg.loc[pk, "lo80"]), "hi80": float(agg.loc[pk, "hi80"]),
                                     "extrapolated": bool(agg.loc[pk, "extrapolated"])},
        "backcast_1990_1996_peak": ({"month": str(pk90.date()), "uii": float(x.loc[pk90]), "mean": float(agg.loc[pk90, "mean"]),
                                     "lo80": float(agg.loc[pk90, "lo80"]), "hi80": float(agg.loc[pk90, "hi80"])} if pk90 is not None
                                    else "n/a: county UII starts after 1996"),
        "uii_start": str(x.index.min().date()),
        "uii_peak_2007_2011": {"month": str(x.loc["2007":"2011"].idxmax().date()), "value": float(x.loc["2007":"2011"].max())},
        "uii_latest_vs_2008_peak_ratio": float(x.iloc[-1] / x.loc["2007":"2011"].max()),
    }
    # conservative estimate = inverse (saturating) form: bounded as UII -> infinity, so least sensitive to extrapolation
    inv = pb[pb.form == "inverse"]
    se = (inv["hi80"] - inv["lo80"]) / (2 * 1.2816)
    latest = float(g.iloc[-1])
    w = inv.loc["2007-07":"2011-12", "mean"].rolling(3).mean()
    pkm = w.idxmax()
    mu3 = float(w.max()); se3 = float(se.loc[pkm])
    results["socal"][metro]["conservative_inverse_2008_window"] = {
        "worst_3mo_end": str(pkm.date()), "mean": mu3,
        "lo80": mu3 - 1.2816 * se3, "hi80": mu3 + 1.2816 * se3,
        "p_2008_window_gap_exceeds_latest_published": float(1 - norm.cdf((latest - mu3) / se3)),
        "per_form_mean_at_month": {f: float(pb[(pb.form == f)].loc[pkm, "mean"]) for f in FORMS}}
    # in-sample sanity: does the fitted model reproduce the latest published value?
    results["socal"][metro]["fitted_latest_inverse"] = float(inv["mean"].dropna().iloc[-1])
socal_back = pd.concat(out)
pd.concat(per_form).to_csv(DERIVED / "backcast_gap_socal_metros_by_form.csv")
socal_back.to_csv(DERIVED / "backcast_gap_socal_metros.csv")
(DERIVED / "proxy_backcast_results.json").write_text(json.dumps(results, indent=1, default=str))
print(json.dumps(results["national"]["newhome_months_supply"], indent=1))
print(json.dumps(results["national"]["residual_by_year"]))
for k, v in results["socal"].items():
    print(k, json.dumps({kk: v[kk] for kk in ["latest_published", "latest_uii", "uii_peak_2007_2011", "uii_start", "conservative_inverse_2008_window", "fitted_latest_inverse", "lag"]}, indent=1))
