"""Phase 4: 2027-2029 forecast, United States and Southern California.

Three independent approaches + an inverse-MAPE ensemble, scenario-conditional:
  (a) statistical  - SARIMAX(1,1,0) with exogenous [30y rate, unemployment]  ("sarimax")
                     ETS(A,Ad,N) damped-trend exponential smoothing on logs  ("ets")
  (b) structural   - regression with AR(1) errors on [rate lock-in share, log payment-to-income,
                     unemployment] for sales / inventory / months' supply / DOM / new listings / gap;
                     price = 12-month log growth on [months' supply, unemployment]  ("structural")
  (c) analog       - % paths from 1981-10 (1982 rate peak, Census new homes), 1991-01 (C.A.R. 1990s
                     California downturn) and 2010-01 (2010-13, Census + C.A.R.)  ("analog")
Backtest: rolling origins every 6 months 2016-01..2024-06; targets are the average level over months
1-12 (h12) and 13-24 (h24) after the origin (this matches the annual values we publish); exogenous
inputs held flat at the origin value (no-change), with an oracle (realised-exog) diagnostic.

Outputs: data/derived/forecast_scenarios.csv, forecast_backtest.csv, forecast_consensus_compare.csv,
output/forecast_notes.md, output/charts/forecast_*.{html,png}.
Run: python3 -I code/05_forecast.py   (from the market_study root or anywhere; ~5-10 min)
"""
from __future__ import annotations

import glob
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402
from statsmodels.tsa.exponential_smoothing.ets import ETSModel  # noqa: E402
from statsmodels.tsa.seasonal import STL  # noqa: E402
from statsmodels.tsa.statespace.sarimax import SARIMAX  # noqa: E402

from common import C, CHARTS, CLEAN, DERIVED, OUT, base_layout, save  # noqa: E402

warnings.simplefilter("ignore")   # statsmodels convergence chatter (set after import: statsmodels resets filters)

RNG = np.random.default_rng(20261217)
R = 200                     # simulation repetitions per model
END = pd.Timestamp("2029-12-01")
YEARS = [2027, 2028, 2029]
ORIGINS = pd.date_range("2016-01-01", "2024-06-01", freq="6MS")
MIN_TRAIN = 36
MODELS = ["sarimax", "ets", "structural", "analog"]
SCEN = ["Base", "Bull", "Bear"]
SCOL = {"Base": C["today"], "Bull": C["third"], "Bear": C["y2008"]}
SOCAL = ["Los Angeles County, CA", "Orange County, CA", "San Diego County, CA", "Riverside County, CA",
         "San Bernardino County, CA", "Ventura County, CA"]
SOCAL_METROS = ["Los Angeles, CA metro area", "Anaheim, CA metro area", "Riverside, CA metro area",
                "San Diego, CA metro area"]
CAR_SC = "Southern California (C.A.R. region)"
DOWN_PAYMENT = 0.20         # PTI convention (as in NAR/C.A.R. affordability indices)
HOURS_PER_MONTH = 40 * 52 / 12
PTI_LAG = 12                # PTI uses the median price 12 months earlier

# ----------------------------------------------------------------------------------------------
# 1. DATA
# ----------------------------------------------------------------------------------------------
nat = pd.read_parquet(DERIVED / "national_monthly.parquet")
nat.index = pd.to_datetime(nat.index)
nat["unrate"] = nat["unrate"].interpolate(limit_area="inside")   # Oct-2025 BLS release missing
nat["cpi"] = nat["cpi"].interpolate(limit_area="inside")
sc_long = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
sc_long["date"] = pd.to_datetime(sc_long["date"])
cons = pd.read_parquet(CLEAN / "c_consensus_forecasts.parquet")
bs = pd.read_parquet(CLEAN / "b_redfin_buyers_sellers.parquet")
bs["date"] = pd.to_datetime(bs["date"])


def scw(metric, geos):
    d = sc_long[(sc_long.metric == metric) & (sc_long.geo.isin(geos))]
    return d.pivot_table(index="date", columns="geo", values="value").sort_index()


def clean_idx(s):
    s = s.dropna().sort_index()
    s.index = pd.DatetimeIndex(s.index)
    return s.asfreq("MS")


# SoCal aggregates (6 counties, Redfin NSA): sums for counts, sold-weighted means for ratios
sold_c = scw("rf_sold", SOCAL).dropna()
act_c = scw("rf_active", SOCAL).reindex(sold_c.index)
ms_c = scw("rf_months_supply", SOCAL).reindex(sold_c.index)
dom_c = scw("rf_dom", SOCAL).reindex(sold_c.index)
sc_sales = sold_c.sum(axis=1)
sc_active = act_c.sum(axis=1)
sc_ms = (ms_c * sold_c).sum(axis=1) / sc_sales          # = implied total inventory / total sales
sc_dom = (dom_c * sold_c).sum(axis=1) / sc_sales         # sold-weighted mean of county medians (approx.)
sc_price = scw("car_median_price", [CAR_SC])[CAR_SC]     # C.A.R. SoCal region median SFH price (NSA)
sc_ur = scw("unrate", SOCAL).dropna().mean(axis=1)       # equal-weight county mean, NSA
bsw = bs[bs.geo.isin(SOCAL_METROS) & bs.series.isin(["rf_bs_sellers", "rf_bs_buyers"])].pivot_table(
    index="date", columns="series", values="value", aggfunc="sum")
sc_gap = (bsw["rf_bs_sellers"] / bsw["rf_bs_buyers"] - 1) * 100

SER = {  # key -> raw series, seasonal flag, log flag, units, label
    ("US", "sales"): dict(raw=nat.rf_sold, nsa=False, log=True, label="Existing-home sales (Redfin count)"),
    ("US", "inventory"): dict(raw=nat.rf_active, nsa=False, log=True, label="Active listings (Redfin)"),
    ("US", "months_supply"): dict(raw=nat.rf_months_supply, nsa=False, log=True, label="Months' supply (Redfin)"),
    ("US", "dom"): dict(raw=nat.rf_dom, nsa=False, log=True, label="Median days on market (Redfin)"),
    ("US", "price"): dict(raw=nat.rf_median_sale_price, nsa=False, log=True, label="Median sale price (Redfin)"),
    ("US", "gap"): dict(raw=nat.rf_gap, nsa=False, log=False, label="Redfin gap (% more sellers than buyers)"),
    ("US", "new_listings"): dict(raw=nat.rf_new_listings, nsa=False, log=True, label="New listings (Redfin)"),
    ("SoCal", "sales"): dict(raw=sc_sales, nsa=True, log=True, label="Sales, 6 SoCal counties (Redfin)"),
    ("SoCal", "inventory"): dict(raw=sc_active, nsa=True, log=True, label="Active listings, 6 counties (Redfin)"),
    ("SoCal", "months_supply"): dict(raw=sc_ms, nsa=True, log=True, label="Months' supply, 6 counties (Redfin)"),
    ("SoCal", "dom"): dict(raw=sc_dom, nsa=True, log=True, label="Median DOM, 6 counties (Redfin, sales-weighted)"),
    ("SoCal", "price"): dict(raw=sc_price, nsa=True, log=True, label="Median SFH price, C.A.R. SoCal region"),
    ("SoCal", "gap"): dict(raw=sc_gap, nsa=False, log=False, label="Redfin gap, 4 SoCal metros"),
}
for k, v in SER.items():
    v["raw"] = clean_idx(v["raw"].loc["2012":])
SPAN = {k: (v["raw"].index.min(), v["raw"].index.max()) for k, v in SER.items()}


def sa(s, upto=None, log=True):
    """STL seasonal adjustment using only data up to `upto` (no look-ahead)."""
    s = s.loc[:upto].dropna() if upto is not None else s.dropna()
    x = np.log(s) if log else s
    st = STL(x, period=12, robust=True).fit()
    out = x - st.seasonal
    return np.exp(out) if log else out


def get_sa(key, upto=None):
    v = SER[key]
    s = v["raw"].loc[:upto] if upto is not None else v["raw"]
    return sa(s, log=v["log"]) if v["nsa"] else s


def ur_series(geo, upto=None):
    if geo == "US":
        return clean_idx(nat.unrate.loc["2000":upto] if upto is not None else nat.unrate.loc["2000":])
    return sa(clean_idx(sc_ur.loc[:upto] if upto is not None else sc_ur), log=False)


# ---- rate lock-in share from NMDB buckets ---------------------------------------------------
BUCKETS = ["nmdb_rate_lt3", "nmdb_rate_3_4", "nmdb_rate_4_5", "nmdb_rate_5_6", "nmdb_rate_ge6"]
EDGES = [(2.0, 3.0), (3.0, 4.0), (4.0, 5.0), (5.0, 6.0), (6.0, 8.0)]  # uniform within bucket (assumption)
bk = nat[BUCKETS].dropna()
bk = bk.div(bk.sum(axis=1), axis=0) * 100
bq = bk.resample("QS").first()
# quarterly share-decay ("turnover") of the closed low-rate buckets, 2023Q1-last
_hz = [1 - (bq[c].iloc[-1] / bq.loc["2023-01-01", c]) ** (1 / (len(bq.loc["2023-01-01":]) - 1))
       for c in BUCKETS[:3]]
Q_TURN = float(np.mean(_hz))
M_TURN = 1 - (1 - Q_TURN) ** (1 / 3)


def share_below(shares, thr):
    return sum(sh * np.clip((thr - lo) / (hi - lo), 0, 1) for sh, (lo, hi) in zip(shares, EDGES))


def bucket_of(r):
    return 0 if r < 3 else 1 if r < 4 else 2 if r < 5 else 3 if r < 6 else 4


def lockin(rate_path: pd.Series):
    """Share (%) of outstanding mortgages with note rate < market rate - 1pp. Buckets observed to the
    last NMDB quarter, then projected: each month M_TURN of every bucket pays off and is replaced by new
    loans at that month's market rate."""
    out = {}
    last = bk.index.max()
    sh = None
    for d, r in rate_path.items():
        if d <= last and d in bk.index:
            sh = bk.loc[d].values.astype(float)
        elif d > last:
            if sh is None:
                sh = bk.loc[last].values.astype(float)
            sh = sh * (1 - M_TURN)
            sh[bucket_of(r)] += M_TURN * 100
        else:
            continue
        out[d] = share_below(sh, r - 1.0)
    return pd.Series(out)


def pmt(price, rate):
    i = rate / 1200
    return (1 - DOWN_PAYMENT) * price * i / (1 - (1 + i) ** -360)


income = nat.ahe * HOURS_PER_MONTH   # monthly income proxy: private AHE x 40h x 52/12 (an index, not HH income)


def log_pti(price, rate, inc):
    return np.log(pmt(price, rate) / inc)


# ----------------------------------------------------------------------------------------------
# 2. SCENARIO ASSUMPTIONS (inputs, not data; macro anchors pulled from the verified consensus file)
# ----------------------------------------------------------------------------------------------
def cval(org, metric, period):
    m = cons[(cons.org.str.contains(org, regex=False)) & (cons.metric == metric) & (cons.period == str(period))]
    return float(m.value.iloc[0])


SEP = "Federal Reserve (FOMC SEP)"
PCE = {y: cval(SEP, "PCE inflation, Q4/Q4", y) for y in [2026, 2027, 2028, 2029]}
UR_SEP = {y: cval(SEP, "unemployment rate, Q4 average", y) for y in [2027, 2028, 2029]}
RATE_DEC26 = float(nat.mort30.dropna().iloc[-1])           # Dec-2026 PMMS monthly avg (partial month)
RATE_2027_CONS = np.mean([cval("Redfin", "30-yr fixed mortgage rate, annual average", 2027),
                          cval("NAR", "30-yr fixed mortgage rate, annual average", 2027)])
# base: linear glide so the 2027 average equals the mean of the two December-2026 publications
BASE_DEC27 = RATE_DEC26 + (RATE_2027_CONS - RATE_DEC26) / (6.5 / 12)
UR_NOW = float(nat.unrate.dropna().iloc[-1])
SCN_ASSUME = {
    "Base": dict(rate=[("2027-12-01", BASE_DEC27), ("2028-12-01", BASE_DEC27 - 0.2), ("2029-12-01", BASE_DEC27 - 0.35)],
                 ur=[("2027-11-01", UR_SEP[2027]), ("2028-11-01", UR_SEP[2028]), ("2029-11-01", UR_SEP[2029])],
                 ai_socal=0.0,
                 story="PMMS glides to {:.1f}% by Dec-2027 (2027 avg = Redfin/NAR mean); unemployment = SEP median."),
    "Bull": dict(rate=[("2027-12-01", 6.0), ("2028-12-01", 5.75), ("2029-12-01", 5.75)],
                 ur=[("2027-11-01", UR_NOW), ("2029-11-01", UR_NOW)], ai_socal=0.0,
                 story="PMMS 6.0% by Dec-2027, 5.75% in 2028-29; unemployment flat."),
    "Bear": dict(rate=[("2027-06-01", 7.5), ("2027-12-01", 7.25), ("2028-12-01", 6.6), ("2029-12-01", 6.4)],
                 ur=[("2027-12-01", 5.5), ("2028-06-01", 6.0), ("2029-12-01", 5.5)], ai_socal=0.5,
                 story="Stagflationary layoffs: PMMS >7% through 2027; US unemployment 5.5% by Dec-2027, 6.0% mid-2028; "
                       "AI tech/white-collar disruption adds +0.5pp in SoCal beyond its US beta."),
}
SCN_ASSUME["Base"]["story"] = SCN_ASSUME["Base"]["story"].format(BASE_DEC27)

# SoCal unemployment beta to US (12-month changes, 1991-2026; data-derived)
_u = pd.concat([ur_series("US").diff(12), ur_series("SoCal").diff(12)], axis=1, keys=["us", "sc"]).dropna()
SC_UR_BETA = float(np.polyfit(_u.us, _u.sc, 1)[0])


def interp_path(start_date, start_val, anchors, dates):
    xs = [pd.Timestamp(start_date)] + [pd.Timestamp(d) for d, _ in anchors]
    ys = [start_val] + [v for _, v in anchors]
    xo = np.array([x.toordinal() for x in xs])
    return pd.Series(np.interp([d.toordinal() for d in dates], xo, ys), index=dates)


FULL_IDX = pd.date_range("2012-01-01", END, freq="MS")


def rate_path(scn):
    hist = nat.mort30.dropna()
    fut = pd.date_range(hist.index.max() + pd.offsets.MonthBegin(1), END, freq="MS")
    p = interp_path(hist.index.max(), hist.iloc[-1], SCN_ASSUME[scn]["rate"], fut)
    return pd.concat([hist, p])


def ur_path(scn, geo):
    us = ur_series("US")
    fut = pd.date_range(us.index.max() + pd.offsets.MonthBegin(1), END, freq="MS")
    usp = pd.concat([us, interp_path(us.index.max(), us.iloc[-1], SCN_ASSUME[scn]["ur"], fut)])
    if geo == "US":
        return usp
    sc = ur_series("SoCal")
    fut = pd.date_range(sc.index.max() + pd.offsets.MonthBegin(1), END, freq="MS")
    d_us = usp.loc[fut] - usp.loc[sc.index.max()]
    ai = interp_path(sc.index.max(), 0.0, [("2027-12-01", SCN_ASSUME[scn]["ai_socal"])], fut)
    return pd.concat([sc, sc.iloc[-1] + SC_UR_BETA * d_us + ai])


def cpi_path():
    hist = nat.cpi.dropna()
    fut = pd.date_range(hist.index.max() + pd.offsets.MonthBegin(1), END, freq="MS")
    vals, lvl = [], hist.iloc[-1]
    for d in fut:
        lvl *= (1 + PCE[d.year] / 100) ** (1 / 12)   # SEP PCE used as the CPI path (stated proxy)
        vals.append(lvl)
    return pd.concat([hist, pd.Series(vals, index=fut)])


CPI = cpi_path()
_rw = (np.log(nat.ahe).diff() - np.log(nat.cpi).diff()).dropna().iloc[-36:].mean()


def income_path():
    hist = income.dropna()
    fut = pd.date_range(hist.index.max() + pd.offsets.MonthBegin(1), END, freq="MS")
    g = np.log(CPI).diff().loc[fut] + _rw
    return pd.concat([hist, hist.iloc[-1] * np.exp(g.cumsum())])


INC = income_path()

# ----------------------------------------------------------------------------------------------
# 3. ANALOG PATHS
# ----------------------------------------------------------------------------------------------
A_START = {"1982": nat.mort30.loc["1981":"1982"].idxmax(), "1991": pd.Timestamp("1991-01-01"),
           "2010": pd.Timestamp("2010-01-01")}
A_LABEL = {"1982": f"1982 rate peak ({A_START['1982']:%b %Y}, Census new homes)",
           "1991": "1990s California downturn (Jan 1991, C.A.R.)", "2010": "2010-13 (Jan 2010, Census + C.A.R.)"}


def car(geo, metric, sa_it=True):
    s = clean_idx(sc_long[(sc_long.geo == geo) & (sc_long.metric == metric)].set_index("date")["value"])
    if sa_it and metric != "car_sales_saar":
        s = sa(s.loc[:"2019-12"].interpolate(limit_area="inside"))   # seasonal factors from pre-2020 data only
    return s


def car_counties_ratio(metric, start, n):
    rs = []
    for g in SOCAL:
        s = car(g, metric)
        if start in s.index and pd.notna(s.loc[start]) and s.index.min() <= start:
            r = ratio_from(s, start, n)
            if len(r) == n and not np.isnan(r).any():
                rs.append(r)
    return np.mean(rs, axis=0)


def ratio_from(s, start, n):
    s = s.dropna()
    s = s.rolling(3, center=True, min_periods=1).mean()   # 3-month centred smoothing of monthly noise
    return (s / s.loc[start]).loc[start:].iloc[1:n + 1].values


def car_ca_inventory():
    return car("California", "car_months_supply") * car("California", "car_sales_saar", sa_it=False) / 12


SRC = {
    "nh_sales": lambda: nat.nh_sales_saar, "nh_inv": lambda: nat.nh_for_sale, "nh_ms": lambda: nat.nh_months_supply,
    "nh_dom": lambda: nat.nh_median_months_for_sale, "nh_price": lambda: nat.mspus_q,
    "ca_sales": lambda: car("California", "car_sales_saar", sa_it=False), "ca_inv": car_ca_inventory,
    "ca_ms": lambda: car("California", "car_months_supply"), "ca_dom": lambda: car("California", "car_dom"),
    "ca_price": lambda: car("California", "car_median_price"),
    "scr_ms": lambda: car(CAR_SC, "car_months_supply"), "scr_dom": lambda: car(CAR_SC, "car_dom"),
    "scr_price": lambda: car(CAR_SC, "car_median_price"),
}
AMAP = {
    ("US", "sales"): {"1982": "nh_sales", "1991": "ca_sales", "2010": "nh_sales"},
    ("US", "inventory"): {"1982": "nh_inv", "1991": "ca_inv", "2010": "nh_inv"},
    ("US", "months_supply"): {"1982": "nh_ms", "1991": "ca_ms", "2010": "nh_ms"},
    ("US", "dom"): {"1982": "nh_dom", "1991": "ca_dom", "2010": "nh_dom"},
    ("US", "price"): {"1982": "nh_price", "1991": "ca_price", "2010": "nh_price"},
    ("SoCal", "sales"): {"1982": "nh_sales", "1991": "ca_sales", "2010": "ca_sales"},
    ("SoCal", "inventory"): {"1982": "nh_inv", "1991": "ca_inv", "2010": "ca_inv"},
    ("SoCal", "months_supply"): {"1982": "nh_ms", "1991": "cty:car_months_supply", "2010": "scr_ms"},
    ("SoCal", "dom"): {"1982": "nh_dom", "1991": "cty:car_dom", "2010": "scr_dom"},
    ("SoCal", "price"): {"1982": "nh_price", "1991": "cty:car_median_price", "2010": "scr_price"},
}
NA = 40
ANALOG = {}
for key, mp in AMAP.items():
    ANALOG[key] = {}
    for a, src in mp.items():
        if src.startswith("cty:"):
            ANALOG[key][a] = car_counties_ratio(src[4:], A_START[a], NA)
        else:
            ANALOG[key][a] = ratio_from(SRC[src](), A_START[a], NA)

# ----------------------------------------------------------------------------------------------
# 4. MODELS  (all return mean path and simulated paths in *level* space, h months)
# ----------------------------------------------------------------------------------------------


def _tr(y, log):
    return np.log(y) if log else y


def _inv(x, log):
    return np.exp(x) if log else x


SIGNS = {  # theory-consistent signs; a regressor with the wrong sign is dropped and the model refitted
    "sales": {"mort30": -1, "ur": -1, "lockin": -1, "logpti": -1},
    "months_supply": {"mort30": 1, "ur": 1, "lockin": 1, "logpti": 1},
    "dom": {"mort30": 1, "ur": 1, "lockin": 1, "logpti": 1},
    "gap": {"mort30": 1, "ur": 1, "lockin": 1, "logpti": 1},
    "new_listings": {"lockin": -1},
    "inventory": {},
    "price": {"mort30": -1, "ur": -1, "ms": -1},
}


def fit_signed(yt, X, order, trend, signs):
    cols = list(X.columns)
    for _ in range(len(cols) + 1):
        res = SARIMAX(yt, exog=X[cols] if cols else None, order=order, trend=trend).fit(disp=False, maxiter=100)
        bad = [c for c in cols if c in signs and np.sign(res.params[c]) != signs[c]]
        if not bad:
            break
        cols = [c for c in cols if c not in bad]
    return res, cols


def _fc(res, cols, h, Xf, Xo):
    xf = Xf[cols] if cols else None
    mean = res.get_forecast(h, exog=xf).predicted_mean.values
    sims = res.simulate(h, repetitions=R, anchor="end", exog=xf).values.T
    orc = res.get_forecast(h, exog=Xo[cols] if cols else None).predicted_mean.values if Xo is not None else None
    return mean, sims, orc


def m_sarimax(y, X, Xf, h, log, Xo=None, signs=None):
    res, cols = fit_signed(_tr(y, log), X, (1, 1, 0), "n", signs or {})
    mean, sims, orc = _fc(res, cols, h, Xf, Xo)
    return _inv(mean, log), _inv(sims, log), (_inv(orc, log) if orc is not None else None)


def m_ets(y, h, log):
    res = ETSModel(_tr(y, log).asfreq("MS"), error="add", trend="add", damped_trend=True).fit(disp=False, maxiter=200)
    mean = res.forecast(h).values
    sims = res.simulate(h, repetitions=R, anchor="end").values.T
    return _inv(mean, log), _inv(sims, log)


def m_struct(y, X, Xf, h, log, Xo=None, signs=None):
    res, cols = fit_signed(_tr(y, log), X, (1, 0, 0), "c", signs or {})
    mean, sims, orc = _fc(res, cols, h, Xf, Xo)
    return _inv(mean, log), _inv(sims, log), (_inv(orc, log) if orc is not None else None), res


def m_struct_price(p, X, Xf, h, Xo=None):
    """12-month log growth (x100) on [months' supply, unemployment], AR(1) errors; levels rebuilt."""
    g = (np.log(p).diff(12) * 100).dropna()
    Xg = X.loc[g.index]
    res, cols = fit_signed(g, Xg, (1, 0, 0), "c", SIGNS["price"])
    lp = np.log(p.values)

    def rebuild(gp):
        gp = np.atleast_2d(gp)
        out = np.empty_like(gp)
        hist = np.tile(lp[-12:], (gp.shape[0], 1))
        full = np.concatenate([hist, out], axis=1)
        for k in range(gp.shape[1]):
            full[:, 12 + k] = full[:, k] + gp[:, k] / 100
        return np.exp(full[:, 12:])

    mean, sims, orc = _fc(res, cols, h, Xf, Xo)
    return rebuild(mean)[0], rebuild(sims), (rebuild(orc)[0] if orc is not None else None), res


def m_analog(key, level, h, which=None):
    paths = ANALOG.get(key)
    if not paths:
        return None
    arr = {a: level * paths[a][:h] for a in paths if which is None or a == which}
    return arr


# ----------------------------------------------------------------------------------------------
# 5. EXOGENOUS MATRICES
# ----------------------------------------------------------------------------------------------


def price_sa(geo, upto=None):
    return get_sa((geo, "price"), upto)


def exog_hist(geo, upto, rate=None, ur=None, price=None):
    """Historical [mort30, ur, lockin, logpti] up to `upto`, short series forward-filled to `upto`."""
    rate = nat.mort30.dropna() if rate is None else rate
    ur = ur_series(geo, upto) if ur is None else ur
    price = price_sa(geo, upto) if price is None else price
    idx = pd.date_range("2012-01-01", upto, freq="MS")
    L = lockin(rate.loc["2013-01":upto])
    df = pd.DataFrame(index=idx)
    df["mort30"] = rate.reindex(idx)
    df["ur"] = ur.reindex(idx).ffill()
    df["lockin"] = L.reindex(idx)
    p = price.reindex(idx).ffill().shift(PTI_LAG)   # predetermined price (avoids price-demand simultaneity)
    df["logpti"] = log_pti(p, df["mort30"], INC.reindex(idx).ffill())
    return df


def flat_future(dfh, h):
    last = dfh.ffill().iloc[-1]
    idx = pd.date_range(dfh.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS")
    return pd.DataFrame(np.tile(last.values, (h, 1)), index=idx, columns=dfh.columns)


STAT_X = ["mort30", "ur"]
STRUCT_X = ["lockin", "logpti", "ur"]

# ----------------------------------------------------------------------------------------------
# 6. BACKTEST
# ----------------------------------------------------------------------------------------------


def wavg(arr, w):
    """average of months in window w (1: months 1-12, 2: 13-24, 3: 25-36) along last axis."""
    sl = slice(12 * (w - 1), 12 * w)
    return np.asarray(arr)[..., sl].mean(axis=-1)


ORDER = ["months_supply", "sales", "inventory", "dom", "new_listings", "gap", "price"]
bt_rows = []
ms_cache = {}
full_exog_cache = {}


def realised_exog(geo):
    if geo not in full_exog_cache:
        full_exog_cache[geo] = exog_hist(geo, SPAN[(geo, "sales")][1])
    return full_exog_cache[geo]


print("Backtest ...", flush=True)
for key in sorted(SER, key=lambda k: (k[0], ORDER.index(k[1]))):
    geo, var = key
    v = SER[key]
    for org in ORIGINS:
        raw = v["raw"]
        if raw.loc[:org].dropna().shape[0] < MIN_TRAIN or raw.index.max() < org + pd.DateOffset(months=24):
            continue
        y = get_sa(key, org).dropna()
        Xh = exog_hist(geo, org)
        fidx = pd.date_range(org + pd.offsets.MonthBegin(1), periods=24, freq="MS")
        Xf = flat_future(Xh, 24)
        Xo = realised_exog(geo).reindex(fidx).ffill()
        act = raw.reindex(fidx)
        if act.isna().sum() > 2:
            continue
        actual = [act.iloc[:12].mean(), act.iloc[12:].mean()]
        res = {}
        t0 = max(y.index.min(), Xh.dropna().index.min())
        yy = y.loc[t0:]
        try:
            mu, sims, orc = m_sarimax(yy, Xh.loc[yy.index, STAT_X], Xf[STAT_X], 24, v["log"], Xo[STAT_X], SIGNS[var])
            res["sarimax"] = (mu, sims, orc)
        except Exception as e:  # noqa: BLE001
            print("  sarimax fail", key, org.date(), e)
        try:
            mu, sims = m_ets(y, 24, v["log"])
            res["ets"] = (mu, sims, None)
        except Exception as e:  # noqa: BLE001
            print("  ets fail", key, org.date(), e)
        try:
            if var == "price":
                msx = ms_cache.get((geo, org))
                Xp = pd.DataFrame({"ms": get_sa((geo, "months_supply"), org), "ur": Xh["ur"]}).dropna()
                p = y.loc[Xp.index.min():]
                Xp = Xp.reindex(p.index).ffill()
                Xpf = pd.DataFrame({"ms": msx[0], "ur": Xf["ur"].values}, index=fidx)
                Xpo = pd.DataFrame({"ms": get_sa((geo, "months_supply")).reindex(fidx).ffill().values,
                                    "ur": Xo["ur"].values}, index=fidx)
                mu, sims, orc, _ = m_struct_price(p, Xp, Xpf, 24, Xpo)
            else:
                mu, sims, orc, _ = m_struct(yy, Xh.loc[yy.index, STRUCT_X], Xf[STRUCT_X], 24, v["log"], Xo[STRUCT_X], SIGNS[var])
                if var == "months_supply":
                    ms_cache[(geo, org)] = (mu,)
            res["structural"] = (mu, sims, orc)
        except Exception as e:  # noqa: BLE001
            print("  struct fail", key, org.date(), e)
        if key in ANALOG:
            lvl = y.iloc[-3:].mean()
            arr = m_analog(key, lvl, 24)
            stack = np.vstack(list(arr.values()))
            res["analog"] = (stack.mean(axis=0), stack, None)
        for m, (mu, sims, orc) in res.items():
            for w in (1, 2):
                f = float(wavg(mu, w))
                sw = wavg(sims, w)
                lo, hi = (np.nanmin(sw), np.nanmax(sw)) if m == "analog" else np.nanpercentile(sw, [10, 90])
                bt_rows.append(dict(geo=geo, series=var, model=m, origin=org, horizon=12 * w, forecast=f,
                                    actual=actual[w - 1], lo=lo, hi=hi,
                                    oracle=float(wavg(orc, w)) if orc is not None else np.nan))
    print("  done", key, flush=True)

bt = pd.DataFrame(bt_rows)
LEVEL_SERIES = {"gap"}


def err(df):
    if df.series.iloc[0] in LEVEL_SERIES:
        return (df.forecast - df.actual).abs(), (df.oracle - df.actual).abs()
    return ((df.forecast - df.actual).abs() / df.actual.abs()) * 100, ((df.oracle - df.actual).abs() / df.actual.abs()) * 100


summ = []
for (g, s, m, h), d in bt.groupby(["geo", "series", "model", "horizon"]):
    e, eo = err(d)
    summ.append(dict(geo=g, series=s, model=m, horizon=h, n_origins=len(d),
                     err_metric="MAE_pp" if s in LEVEL_SERIES else "MAPE_pct", error=e.mean(),
                     coverage80=((d.actual >= d.lo) & (d.actual <= d.hi)).mean() * 100,
                     error_oracle_exog=eo.mean() if d.oracle.notna().any() else np.nan,
                     bias_pct=((d.forecast / d.actual - 1).median() * 100) if s not in LEVEL_SERIES else (d.forecast - d.actual).median()))
summ = pd.DataFrame(summ)

# inverse-error weights per series (average of h12 and h24 error)
W = {}
for (g, s), d in summ.groupby(["geo", "series"]):
    e = d.groupby("model").error.mean()
    inv = 1 / e
    W[(g, s)] = (inv / inv.sum()).to_dict()
summ["weight"] = [W[(r.geo, r.series)].get(r.model, np.nan) for r in summ.itertuples()]

# ensemble backtest (weighted geometric mean for log series), leave-one-origin-out empirical intervals
ens_err = {}
for (g, s, h), d in bt.groupby(["geo", "series", "horizon"]):
    piv = d.pivot_table(index="origin", columns="model", values="forecast")
    act = d.groupby("origin").actual.first()
    w = pd.Series(W[(g, s)])
    piv = piv[[c for c in w.index if c in piv]].dropna()
    ww = w[piv.columns] / w[piv.columns].sum()
    if s in LEVEL_SERIES:
        f = (piv * ww).sum(axis=1)
        e = act.loc[f.index] - f
        ape = e.abs()
    else:
        f = np.exp((np.log(piv) * ww).sum(axis=1))
        e = np.log(act.loc[f.index] / f)
        ape = (f / act.loc[f.index] - 1).abs() * 100
    cov = []
    for o in e.index:
        rest = e.drop(o)
        rest = rest - rest.median()
        q10, q90 = np.percentile(rest, [10, 90])
        cov.append(q10 <= e.loc[o] - e.drop(o).median() <= q90)
    ens_err[(g, s, h)] = e
    summ = pd.concat([summ, pd.DataFrame([dict(
        geo=g, series=s, model="ensemble", horizon=h, n_origins=len(e),
        err_metric="MAE_pp" if s in LEVEL_SERIES else "MAPE_pct", error=ape.mean(),
        coverage80=np.mean(cov) * 100, error_oracle_exog=np.nan,
        bias_pct=(-e.median() * (1 if s in LEVEL_SERIES else 100)), weight=1.0)])], ignore_index=True)

summ = summ.sort_values(["geo", "series", "horizon", "model"])
summ.round(3).to_csv(DERIVED / "forecast_backtest.csv", index=False)
print(summ.pivot_table(index=["geo", "series"], columns=["model", "horizon"], values="error").round(1).to_string())


def err_q(geo, s, w):
    """centred 10/90 quantiles of ensemble errors for window w (log for ratio series, pp for gap)."""
    if w <= 2:
        e = ens_err[(geo, s, 12 * w)]
        e = e - e.median()
        return np.percentile(e, [10, 90])
    q = err_q(geo, s, 2)
    return q * np.sqrt(30.5 / 18.5)


# ----------------------------------------------------------------------------------------------
# 7. SCENARIO FORECASTS
# ----------------------------------------------------------------------------------------------
SC_ANALOG = {"Base": None, "Bull": "1982", "Bear": "1991"}
paths = {}        # (scn, geo, var) -> monthly p50 Series (SA levels), history + forecast
model_paths = {}  # (scn, geo, var, model) -> forecast-only Series
struct_coefs = {}


def fut_idx(last):
    return pd.date_range(last + pd.offsets.MonthBegin(1), END, freq="MS")


print("Scenario forecasts ...", flush=True)
for scn in SCEN:
    rp = rate_path(scn)
    for geo in ["US", "SoCal"]:
        up = ur_path(scn, geo)
        for var in ORDER:
            key = (geo, var)
            if key not in SER:
                continue
            v = SER[key]
            y = get_sa(key).dropna()
            last = y.index.max()
            fidx = fut_idx(last)
            h = len(fidx)
            Xh = exog_hist(geo, last)
            # scenario exog: price for PTI from the SARIMAX price path (pass 1)
            pr_hist = price_sa(geo)
            if (scn, geo, "price", "sarimax") in model_paths:
                pr_f = model_paths[(scn, geo, "price", "sarimax")]
            else:
                yp = pr_hist.dropna()
                fp = fut_idx(yp.index.max())
                Xph = exog_hist(geo, yp.index.max())
                Xpf = pd.DataFrame({"mort30": rp.reindex(fp).values, "ur": up.reindex(fp).values}, index=fp)
                t0 = Xph.dropna().index.min()
                mu, _, _ = m_sarimax(yp.loc[t0:], Xph.loc[t0:yp.index.max(), STAT_X], Xpf, len(fp), True, signs=SIGNS["price"])
                pr_f = pd.Series(mu, index=fp)
                model_paths[(scn, geo, "price", "sarimax")] = pr_f
            pr_all = pd.concat([pr_hist, pr_f[pr_f.index > pr_hist.index.max()]])
            Xf = pd.DataFrame(index=fidx)
            Xf["mort30"] = rp.reindex(fidx).values
            Xf["ur"] = up.reindex(fidx).values
            Xf["lockin"] = lockin(rp.loc["2013-01":END]).reindex(fidx).values
            pr_all = pr_all.asfreq("MS").ffill()
            Xf["logpti"] = log_pti(pr_all.shift(PTI_LAG).reindex(fidx).values, Xf["mort30"].values, INC.reindex(fidx).values)
            t0 = max(y.index.min(), Xh.dropna().index.min())
            yy = y.loc[t0:]
            out = {}
            mu, _, _ = m_sarimax(yy, Xh.loc[yy.index, STAT_X], Xf[STAT_X], h, v["log"], signs=SIGNS[var])
            out["sarimax"] = mu
            mu, _ = m_ets(y, h, v["log"])
            out["ets"] = mu
            if var == "price":
                msf = model_paths[(scn, geo, "months_supply", "structural")]
                Xp = pd.DataFrame({"ms": get_sa((geo, "months_supply")), "ur": Xh["ur"]}).dropna()
                p = y.loc[Xp.index.min():]
                Xp = Xp.reindex(p.index).ffill()
                msx = pd.concat([get_sa((geo, "months_supply")), msf]).reindex(fidx).ffill()
                Xpf = pd.DataFrame({"ms": msx.values, "ur": Xf["ur"].values}, index=fidx)
                mu, _, _, res = m_struct_price(p, Xp, Xpf, h)
            else:
                mu, _, _, res = m_struct(yy, Xh.loc[yy.index, STRUCT_X], Xf[STRUCT_X], h, v["log"], signs=SIGNS[var])
            out["structural"] = mu
            if scn == "Base":
                struct_coefs[key] = (res.params, res.pvalues)
            if key in ANALOG:
                arr = m_analog(key, y.iloc[-3:].mean(), h, SC_ANALOG[scn])
                stack = np.vstack(list(arr.values()))
                out["analog"] = stack.mean(axis=0)
            w = pd.Series(W[key])
            w = w[[m for m in w.index if m in out]]
            w = w / w.sum()
            if v["log"]:
                ens = np.exp(sum(w[m] * np.log(out[m]) for m in w.index))
            else:
                ens = sum(w[m] * out[m] for m in w.index)
            for m, mu in out.items():
                model_paths[(scn, geo, var, m)] = pd.Series(mu, index=fidx)
            paths[(scn, geo, var)] = pd.concat([y, pd.Series(ens, index=fidx)])
        print("  done", scn, geo, flush=True)

# ----------------------------------------------------------------------------------------------
# 7b. LONG-HISTORY SCENARIO OVERLAY
# The 2012-26 estimation window has no true recession, so its rate/unemployment elasticities are small.
# Scenario deviations from Base = 50% ensemble-implied deviation + 50% long-history deviation, where the
# long-history deviation comes from 1976-2019 regressions of 12-month log changes on 12-month changes in
# the 30y rate and unemployment (lags 0 and 6), on the longest available proxies. Inventory follows the
# identity inventory ~ months' supply x sales; the gap follows its Redfin-era relation to log months' supply.
# ----------------------------------------------------------------------------------------------
import statsmodels.api as sm  # noqa: E402

ca_ur = clean_idx(sc_long[(sc_long.geo == "California") & (sc_long.metric == "unrate")].set_index("date")["value"])


def _dlog12_counties(metric):
    return pd.concat([np.log(car(g, metric)).diff(12) for g in SOCAL], axis=1).mean(axis=1)


LONG_SRC = {
    ("US", "sales"): (lambda: np.log(nat.nh_sales_saar).diff(12), "Census new-home sales"),
    ("US", "months_supply"): (lambda: np.log(nat.nh_months_supply).diff(12), "Census new-home months' supply"),
    ("US", "dom"): (lambda: np.log(nat.nh_median_months_for_sale).diff(12), "Census median months for sale"),
    ("US", "price"): (lambda: np.log(nat.cs_nat_sa).diff(12), "Case-Shiller national"),
    ("SoCal", "sales"): (lambda: np.log(car("California", "car_sales_saar", sa_it=False)).diff(12), "C.A.R. CA existing SFH sales"),
    ("SoCal", "months_supply"): (lambda: np.log(car("California", "car_months_supply")).diff(12), "C.A.R. CA UII"),
    ("SoCal", "dom"): (lambda: np.log(car("California", "car_dom")).diff(12), "C.A.R. CA median DOM"),
    ("SoCal", "price"): (lambda: _dlog12_counties("car_median_price"), "C.A.R. 6-county median price (mean dlog)"),
}
LONG_COEF = {}
for key, (fn, lab) in LONG_SRC.items():
    u = (nat.unrate if key[0] == "US" else ca_ur).diff(12)
    r = nat.mort30.diff(12)
    d = pd.DataFrame({"y": fn(), "r0": r, "r6": r.shift(6), "u0": u, "u6": u.shift(6)}).loc["1976":"2019-12"].dropna()
    m = sm.OLS(d.y, sm.add_constant(d[["r0", "r6", "u0", "u6"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    b = m.params.drop("const").to_dict()
    sg = SIGNS.get(key[1], {})
    for v_, cols in (("mort30", ["r0", "r6"]), ("ur", ["u0", "u6"])):
        if v_ in sg and np.sign(b[cols[0]] + b[cols[1]]) != sg[v_]:
            b[cols[0]] = b[cols[1]] = 0.0
    LONG_COEF[key] = dict(b, n=len(d), src=lab, start=str(d.index.min().date()))

GAP_MS = {}
for geo in ["US", "SoCal"]:
    d = pd.concat([get_sa((geo, "gap")), np.log(get_sa((geo, "months_supply")))], axis=1, keys=["gap", "lms"]).dropna()
    GAP_MS[geo] = float(sm.OLS(d.gap, sm.add_constant(d.lms)).fit().params["lms"])


def long_dev(scn, geo, var, idx):
    dr = (rate_path(scn) - rate_path("Base")).reindex(pd.date_range("2026-01-01", END, freq="MS")).fillna(0)
    du = (ur_path(scn, geo) - ur_path("Base", geo)).reindex(dr.index).fillna(0)
    if var == "inventory":
        return long_dev(scn, geo, "months_supply", idx) + long_dev(scn, geo, "sales", idx)
    if var == "gap":
        return GAP_MS[geo] * long_dev(scn, geo, "months_supply", idx)
    if (geo, var) not in LONG_COEF:
        return None
    b = LONG_COEF[(geo, var)]
    dev = b["r0"] * dr + b["r6"] * dr.shift(6).fillna(0) + b["u0"] * du + b["u6"] * du.shift(6).fillna(0)
    return dev.reindex(idx).values


for scn in ["Bull", "Bear"]:
    for geo in ["US", "SoCal"]:
        for var in ORDER:
            if (scn, geo, var) not in paths:
                continue
            last = SER[(geo, var)]["raw"].index.max()
            pb = paths[("Base", geo, var)]
            ps = paths[(scn, geo, var)]
            fidx = ps.index[ps.index > last]
            ld = long_dev(scn, geo, var, fidx)
            if ld is None:
                continue
            if var in LEVEL_SERIES:
                new = pb.loc[fidx] + 0.5 * (ps.loc[fidx] - pb.loc[fidx]) + 0.5 * ld
            else:
                new = pb.loc[fidx] * np.exp(0.5 * np.log(ps.loc[fidx] / pb.loc[fidx]) + 0.5 * ld)
            paths[(scn, geo, var)] = pd.concat([ps.loc[:last], new])

# ----------------------------------------------------------------------------------------------
# 8. ANNUAL TABLE WITH 80% INTERVALS
# ----------------------------------------------------------------------------------------------
RAW_HIST = {k: v["raw"] for k, v in SER.items()}
UNITS = {"sales": "homes sold, annual total (Redfin count)", "inventory": "active listings, annual avg of monthly (Redfin)",
         "months_supply": "months, annual avg", "dom": "days, annual avg of monthly median",
         "price": "USD, annual avg of monthly median", "price_real": "USD of Nov-2026 (CPI-U), annual avg",
         "gap": "% more sellers than buyers, annual avg", "mort30": "percent, annual avg (Freddie Mac PMMS)",
         "unrate": "percent, annual avg (scenario assumption)", "new_listings": "new listings, annual total (Redfin)",
         "sales_nar_basis": "million, NAR-equivalent annual total"}
NAR_RATIO = float((nat.nar_sales_saar_fred / (nat.rf_sold * 12)).dropna().mean())

# rate uncertainty: unconditional historical dispersion of the window-average PMMS around a no-change forecast
_m = nat.mort30.dropna().loc["1990":]
RATE_Q = {}
for w in (1, 2, 3):
    e = [(_m.iloc[i + 1 + 12 * (w - 1): i + 1 + 12 * w].mean() - _m.iloc[i]) for i in range(len(_m) - 12 * w)]
    e = np.array(e) - np.median(e)
    RATE_Q[w] = np.percentile(e, [10, 90])


def annual(series, year, how):
    s = series.loc[str(year)]
    return s.sum() if how == "sum" else s.mean()


rows = []
for scn in SCEN:
    for geo in ["US", "SoCal"]:
        for var in ORDER:
            if (scn, geo, var) not in paths:
                continue
            p = paths[(scn, geo, var)]
            how = "sum" if var in ("sales", "new_listings") else "mean"
            for i, yr in enumerate(YEARS, start=1):
                p50 = annual(p, yr, how)
                q = err_q(geo, var, i)
                if var in LEVEL_SERIES:
                    lo, hi = p50 + q[0], p50 + q[1]
                else:
                    lo, hi = p50 * np.exp(q[0]), p50 * np.exp(q[1])
                rows.append(dict(scenario=scn, geo=geo, metric=var, year=yr, p10=lo, p50=p50, p90=hi, units=UNITS[var]))
                if var == "price":
                    # real annual avg = mean of monthly real values
                    pr = (p.loc[str(yr)] / CPI.loc[str(yr)] * CPI.loc["2026-11-01"]).mean()
                    rows.append(dict(scenario=scn, geo=geo, metric="price_real", year=yr, p10=pr * np.exp(q[0]),
                                     p50=pr, p90=pr * np.exp(q[1]), units=UNITS["price_real"]))
                if var == "sales" and geo == "US":
                    rows.append(dict(scenario=scn, geo=geo, metric="sales_nar_basis", year=yr,
                                     p10=lo * NAR_RATIO / 1e6, p50=p50 * NAR_RATIO / 1e6, p90=hi * NAR_RATIO / 1e6,
                                     units=UNITS["sales_nar_basis"]))
        # rates and unemployment (scenario inputs)
        rp = rate_path(scn)
        up = ur_path(scn, geo)
        for i, yr in enumerate(YEARS, start=1):
            r50 = rp.loc[str(yr)].mean()
            rows.append(dict(scenario=scn, geo=geo, metric="mort30", year=yr, p10=r50 + RATE_Q[i][0], p50=r50,
                             p90=r50 + RATE_Q[i][1], units=UNITS["mort30"]))
            u50 = up.loc[str(yr)].mean()
            rows.append(dict(scenario=scn, geo=geo, metric="unrate", year=yr, p10=u50, p50=u50, p90=u50,
                             units=UNITS["unrate"]))

# SAI projection: bridge regression of the study's SAI (sai_equal) on our forecast variables, applied to the
# scenario paths. US = sai_national_extended_2012 (Redfin-era components); SoCal = mean of the 6 county SAIs.
SAI_FILES = sorted(glob.glob(str(DERIVED / "sai_*.parquet")))
SAI_NOTE = "SAI projection pending: no data/derived/sai_*.parquet existed when this script ran."
SAI_BRIDGE = {}


def sai_target(geo):
    if geo == "US":
        d = pd.read_parquet(DERIVED / "sai_national_extended_2012.parquet")
        return clean_idx(d["sai_equal"])
    d = pd.read_parquet(DERIVED / "sai_socal.parquet")
    d = d[d.geo.isin(SOCAL)].pivot_table(index="date", columns="geo", values="sai_equal")
    return clean_idx(d.dropna().mean(axis=1))


def sai_X(geo, scn):
    p = paths[(scn, geo, "price")]
    real = p / CPI.reindex(p.index)
    X = pd.DataFrame({"lms": np.log(paths[(scn, geo, "months_supply")]), "ldom": np.log(paths[(scn, geo, "dom")]),
                      "lsales": np.log(paths[(scn, geo, "sales")]), "rgrowth": np.log(real).diff(12) * 100,
                      "mort30": rate_path(scn)})
    return X


if all((DERIVED / f).exists() for f in ["sai_national_extended_2012.parquet", "sai_socal.parquet"]):
    try:
        for geo in ["US", "SoCal"]:
            yv = sai_target(geo)
            Xb = sai_X(geo, "Base")
            d = pd.concat([yv.rename("sai"), Xb], axis=1).loc[:yv.index.max()].dropna()
            mb = sm.OLS(d.sai, sm.add_constant(d.drop(columns="sai"))).fit()
            SAI_BRIDGE[geo] = dict(r2=mb.rsquared, n=len(d), resid_sd=float(mb.resid.std()), last=float(yv.dropna().iloc[-3:].mean()),
                                   last_month=str(yv.dropna().index[-1].date()))
            # band: comonotone p10/p90 of inputs (via ensemble error quantiles) + residual, in quadrature
            for scn in SCEN:
                X = sai_X(geo, scn)
                pred = mb.predict(sm.add_constant(X, has_constant="add"))
                for i, yr in enumerate(YEARS, start=1):
                    p50 = pred.loc[str(yr)].mean()
                    shifts = []
                    for sgn in (-1, 1):
                        Xs = X.loc[str(yr)].copy()
                        for c, var in (("lms", "months_supply"), ("ldom", "dom"), ("lsales", "sales")):
                            q = err_q(geo, var, i)
                            Xs[c] = Xs[c] + (q[1] if np.sign(mb.params[c]) == sgn else q[0])
                            # move each input to the quantile that pushes SAI in direction sgn
                        qp = err_q(geo, "price", i)
                        Xs["rgrowth"] = Xs["rgrowth"] + 100 * (qp[1] if np.sign(mb.params["rgrowth"]) == sgn else qp[0])
                        shifts.append(mb.predict(sm.add_constant(Xs, has_constant="add")).mean() - p50)
                    z = 1.2816 * SAI_BRIDGE[geo]["resid_sd"]
                    lo = p50 - np.sqrt(min(shifts[0], 0) ** 2 + z ** 2)
                    hi = p50 + np.sqrt(max(shifts[1], 0) ** 2 + z ** 2)
                    rows.append(dict(scenario=scn, geo=geo, metric="sai", year=yr, p10=lo, p50=p50, p90=hi,
                                     units="SAI sai_equal (z-score; >0 favours sellers)"))
        SAI_NOTE = (f"SAI (sai_equal) comes from a bridge regression on our paths (R2 US {SAI_BRIDGE['US']['r2']:.2f}, "
                    f"SoCal {SAI_BRIDGE['SoCal']['r2']:.2f}; now {SAI_BRIDGE['US']['last']:+.2f} and {SAI_BRIDGE['SoCal']['last']:+.2f}).")
    except Exception as e:  # noqa: BLE001
        SAI_NOTE = f"SAI files found but the bridge projection failed ({e}); SAI projection pending."
        print("SAI bridge failed:", e)

fc = pd.DataFrame(rows)

# ----------------------------------------------------------------------------------------------
# 9. SCENARIO PROBABILITIES (backtest dispersion x leading indicators)
# ----------------------------------------------------------------------------------------------


def yoy(s, lag=12):
    s = s.dropna()
    return (s.iloc[-1] / s.iloc[-1 - lag] - 1) * 100


IND = {
    "30y rate, 6-month change (pp)": (nat.mort30.dropna().iloc[-1] - nat.mort30.dropna().iloc[-7], "bear_if_pos"),
    "Redfin gap, 3-month change (pp)": (nat.rf_gap.dropna().iloc[-1] - nat.rf_gap.dropna().iloc[-4], "bear_if_pos"),
    "New listings YoY (%)": (yoy(nat.rf_new_listings), "bull_if_pos"),
    "Pending sales YoY (%)": (yoy(nat.rf_pending), "bull_if_pos"),
    "Unemployment rate, 12-month change (pp)": (nat.unrate.dropna().iloc[-1] - nat.unrate.dropna().iloc[-13], "bear_if_pos"),
}
ind_rows, n_bull, n_bear = [], 0, 0
for k, (val, rule) in IND.items():
    bull = (val < 0) if rule == "bear_if_pos" else (val > 0)
    n_bull += int(bull)
    n_bear += int(not bull)
    ind_rows.append((k, val, "Bull" if bull else "Bear"))


def ann_p50(scn, geo, var, yr=2027):
    return fc[(fc.scenario == scn) & (fc.geo == geo) & (fc.metric == var) & (fc.year == yr)].p50.iloc[0]


f_up, f_dn = [], []
for var in ["sales", "price"]:
    base = ann_p50("Base", "US", var)
    up = np.log(ann_p50("Bull", "US", var) / base)
    dn = np.log(ann_p50("Bear", "US", var) / base)
    e = ens_err[("US", var, 12)]
    e = e - e.median()
    f_up.append((e >= up / 2).mean() if up > 0 else 0)   # outcome at least half-way to the alt scenario
    f_dn.append((e <= dn / 2).mean() if dn < 0 else 0)
NONBASE = float(np.clip(np.mean(f_up) + np.mean(f_dn), 0.25, 0.6))
S_BULL = (n_bull + 1) / (n_bull + n_bear + 2)
p_bull = round(NONBASE * S_BULL * 20) / 20
p_bear = round(NONBASE * (1 - S_BULL) * 20) / 20
PROB = {"Bull": p_bull, "Bear": p_bear, "Base": round(1 - p_bull - p_bear, 2)}
fc["prob"] = fc.scenario.map(PROB)
fc = fc[["scenario", "prob", "geo", "metric", "year", "p10", "p50", "p90", "units"]]
fc.round(4).to_csv(DERIVED / "forecast_scenarios.csv", index=False)
print("Probabilities", PROB, "nonbase", NONBASE, "bull share", S_BULL)

# ----------------------------------------------------------------------------------------------
# 10. CONSENSUS COMPARISON
# ----------------------------------------------------------------------------------------------


def base_ann(geo, var, yr):
    return ann_p50("Base", geo, var, yr)


def hist_ann(geo, var, yr, how):
    """2026 annual from SA history + Dec base forecast."""
    return annual(paths[("Base", geo, var)], yr, how)


lockin_now = float(lockin(nat.mort30.dropna().loc["2013":]).iloc[-1])
ours = {
    ("US", "sales_yoy", 2027): base_ann("US", "sales", 2027) / hist_ann("US", "sales", 2026, "sum") * 100 - 100,
    ("US", "sales_level", 2027): base_ann("US", "sales", 2027) * NAR_RATIO / 1e6,
    ("US", "price_yoy", 2027): base_ann("US", "price", 2027) / hist_ann("US", "price", 2026, "mean") * 100 - 100,
    ("US", "rate", 2027): rate_path("Base").loc["2027"].mean(),
    ("SoCal", "sales_yoy", 2027): base_ann("SoCal", "sales", 2027) / hist_ann("SoCal", "sales", 2026, "sum") * 100 - 100,
    ("SoCal", "price_yoy", 2027): base_ann("SoCal", "price", 2027) / hist_ann("SoCal", "price", 2026, "mean") * 100 - 100,
    ("SoCal", "ur", 2027): ur_path("Base", "SoCal").loc["2027"].mean(),
}
for geo in ["US", "SoCal"]:
    p = paths[("Base", geo, "price")]
    ours[(geo, "price_nov_nov", 2027)] = (p.loc["2027-11-01"] / p.loc["2026-11-01"] - 1) * 100
    ours[(geo, "price_nov_feb", 2027)] = (p.loc["2027-02-01"] / p.loc["2026-11-01"] - 1) * 100
    ours[(geo, "price_nov_dec", 2027)] = (p.loc["2026-12-01"] / p.loc["2026-11-01"] - 1) * 100
for yr in [2027, 2028, 2029]:
    ours[("US", "ur_q4", yr)] = ur_path("Base", "US").loc[f"{yr}-10-01":f"{yr}-12-01"].mean()

WHY = {
    "sales": f"Lock-in share {lockin_now:.0f}% at a {RATE_DEC26:.2f}% rate and pendings {IND['Pending sales YoY (%)'][0]:+.0f}% YoY: "
             "the 2027 annual total inherits a weak exit rate from late 2026.",
    "price": f"Months' supply rising (US {nat.rf_months_supply.dropna().iloc[-1]:.1f}) and gap at a record "
             f"{nat.rf_gap.dropna().iloc[-1]:.0f}%: the structural price block implies flat-to-down nominal prices.",
    "rate": "Our base rate is anchored to the mean of the Dec-2026 Redfin and NAR calls by construction.",
    "ur": "Scenario input (SoCal county average beta-scaled to the FOMC SEP path); not a model output.",
}


def stance(diff, higher_is_bull=True, tol=0.15):
    if pd.isna(diff) or abs(diff) <= tol:
        return "in line"
    return ("more bullish" if (diff > 0) == higher_is_bull else "more bearish")


cmp_rows = []
for r in cons.drop_duplicates(["org", "metric", "period", "geography", "value"]).itertuples():
    o, met, per, geo_c = r.org, r.metric, r.period, r.geography
    key, defn, hib, why, unit_note = None, "", True, "", ""
    if met.startswith("existing-home sales, % change") or met.startswith("existing SFH sales, % change"):
        g = "US" if geo_c == "United States" else "SoCal"
        key, defn, why = (g, "sales_yoy", 2027), ("Redfin closed sales, annual total % chg" + (" (6 SoCal counties vs C.A.R. statewide)" if g == "SoCal" else "")), WHY["sales"]
    elif met == "existing-home sales, annual total":
        key, defn, why = ("US", "sales_level", 2027), f"Redfin total x NAR/Redfin ratio {NAR_RATIO:.3f} (13 overlapping months)", WHY["sales"]
    elif "price, % change" in met or "median SFH price, % change" in met:
        g = "US" if geo_c == "United States" else "SoCal"
        key, defn, why = (g, "price_yoy", 2027), ("Redfin median sale price, annual avg % chg" if g == "US" else "C.A.R. SoCal-region median SFH price vs C.A.R. statewide"), WHY["price"]
    elif met.startswith("30-yr fixed"):
        key, defn, hib, why = ("US", "rate", 2027), "PMMS annual average (base path)", False, WHY["rate"]
    elif met.startswith("Zillow Home Value Index"):
        g = "US" if geo_c == "United States" else "SoCal"
        if "2027-11-30" in per:
            key = (g, "price_nov_nov", 2027)
        elif "2027-02-28" in per:
            key = (g, "price_nov_feb", 2027)
        else:
            key = (g, "price_nov_dec", 2027)
        defn = ("Redfin median sale price (SA), Nov-26 to target month" if g == "US"
                else "C.A.R. SoCal-region median SFH (SA), Nov-26 to target month vs Zillow metro ZHVI")
        why = WHY["price"]
    elif met == "unemployment rate, Q4 average" and per in ("2027", "2028", "2029"):
        key, defn, hib, why = ("US", "ur_q4", int(per)), "Base-scenario input (taken from the SEP)", False, "Adopted from SEP by construction."
    elif met == "unemployment rate, annual average" and geo_c == "California":
        key, defn, hib, why = ("SoCal", "ur", 2027), "SoCal 6-county average, base input (vs C.A.R. statewide)", False, WHY["ur"]
    if key is None:
        cmp_rows.append(dict(org=o, publish_date=r.publish_date, metric=met, period=per, geography=geo_c, their_value=r.value,
                             units=r.units, our_base=np.nan, our_definition="not modelled / not comparable",
                             diff=np.nan, stance="n/a", why="Outside the scope of this housing model" if "GDP" in met or "funds" in met or "inflation" in met
                             else "No like-for-like series in our model", url=r.url))
        continue
    ob = ours[key]
    diff = ob - r.value
    cmp_rows.append(dict(org=o, publish_date=r.publish_date, metric=met, period=per, geography=geo_c, their_value=r.value,
                         units=r.units, our_base=round(ob, 2), our_definition=defn, diff=round(diff, 2),
                         stance=stance(diff, hib, tol=0.05 if key[1] == "rate" else 0.25), why=why, url=r.url))
cmp = pd.DataFrame(cmp_rows)
for org in ["Fannie Mae", "MBA", "Realtor.com", "UCLA"]:
    if not cmp.org.str.contains(org, regex=False).any():
        cmp = pd.concat([cmp, pd.DataFrame([dict(org=org, metric="(all)", our_definition="not available",
                                                 stance="n/a", why="Not in the verified consensus file (only in UNVERIFIED search leads; not used)")])],
                        ignore_index=True)
cmp.to_csv(DERIVED / "forecast_consensus_compare.csv", index=False)

# ----------------------------------------------------------------------------------------------
# 11. CHARTS
# ----------------------------------------------------------------------------------------------
SRC_NOTE = ("Source: Redfin Data Center, C.A.R., Census, Freddie Mac PMMS, BLS, FHFA NMDB via study panel (data to Nov 2026); "
            "forecast 05_forecast.py, run 2026-12-17. Bands = 80% intervals from rolling-origin backtest errors.")


def monthly_band(geo, var, fpath, last):
    """p10/p90 monthly band: error quantile interpolated in horizon (0 at origin)."""
    hs = np.arange(1, len(fpath) + 1)
    q1, q2, q3 = err_q(geo, var, 1), err_q(geo, var, 2), err_q(geo, var, 3)
    lo = np.interp(hs, [0, 6.5, 18.5, 30.5, 60], [0, q1[0], q2[0], q3[0], q3[0] * np.sqrt(60 / 30.5)])
    hi = np.interp(hs, [0, 6.5, 18.5, 30.5, 60], [0, q1[1], q2[1], q3[1], q3[1] * np.sqrt(60 / 30.5)])
    if var in LEVEL_SERIES:
        return fpath + lo, fpath + hi
    return fpath * np.exp(lo), fpath * np.exp(hi)


def rgba(hexc, a):
    hexc = hexc.lstrip("#")
    return f"rgba({int(hexc[0:2], 16)},{int(hexc[2:4], 16)},{int(hexc[4:6], 16)},{a})"


def fan(fig, geo, var, scale=1.0, row=None, col=None, hist_from="2016-01-01", showlegend=True):
    y = paths[("Base", geo, var)]
    last = SER[(geo, var)]["raw"].index.max()
    hist = y.loc[hist_from:last] * scale
    kw = dict(row=row, col=col) if row else {}
    fig.add_trace(go.Scatter(x=hist.index, y=hist.values, mode="lines", line=dict(color=C["text"], width=2),
                             name="History (SA)", showlegend=showlegend), **kw)
    for scn in ["Bear", "Bull", "Base"]:
        p = paths[(scn, geo, var)].loc[last + pd.offsets.MonthBegin(1):]
        lo, hi = monthly_band(geo, var, p.values, last)
        x = list(p.index) + list(p.index[::-1])
        fig.add_trace(go.Scatter(x=x, y=list(hi * scale) + list(lo[::-1] * scale), fill="toself",
                                 fillcolor=rgba(SCOL[scn], 0.13), line=dict(width=0), hoverinfo="skip",
                                 showlegend=False), **kw)
    for scn in SCEN:
        p = paths[(scn, geo, var)].loc[last + pd.offsets.MonthBegin(1):]
        px = [last] + list(p.index)
        py = [hist.iloc[-1]] + list(p.values * scale)
        fig.add_trace(go.Scatter(x=px, y=py, mode="lines", line=dict(color=SCOL[scn], width=2.4, dash="dash"),
                                 name=f"{scn} forecast ({PROB[scn]:.0%})", showlegend=showlegend), **kw)
    vl = dict(x=last, line=dict(color=C["today"], width=1, dash="dot"))
    if row:
        fig.add_vline(row=row, col=col, **vl)
    else:
        fig.add_vline(**vl)
    return fig


def pchg(geo, var, scn="Base", y0=2026, y1=2027, how="mean"):
    return (annual(paths[(scn, geo, var)], y1, how) / annual(paths[(scn, geo, var)], y0, how) - 1) * 100


# US sales
fig = go.Figure()
fan(fig, "US", "sales", scale=12 / 1e6)
s27 = pchg("US", "sales", how="sum")
base_layout(fig, f"US existing-home sales: base case {s27:+.1f}% in 2027 as the weak late-2026 pace carries over",
            "Redfin homes sold, SA, annualised (x12), million; dashed = scenario forecasts, shaded = 80% interval",
            SRC_NOTE, ytitle="Million, SAAR (Redfin count basis)")
save(fig, "forecast_fan_us_sales")

# US price
fig = go.Figure()
fan(fig, "US", "price", scale=1 / 1000)
p27 = pchg("US", "price")
base_layout(fig, f"US median sale price: base case {p27:+.1f}% in 2027; Bear takes it lower",
            "Redfin median sale price, SA, $ thousand; dashed = scenario forecasts, shaded = 80% interval",
            SRC_NOTE, ytitle="$ thousand (nominal)")
save(fig, "forecast_fan_us_price")

# SoCal price
fig = go.Figure()
fan(fig, "SoCal", "price", scale=1 / 1000)
sp27 = pchg("SoCal", "price")
base_layout(fig, f"SoCal median SFH price: base case {sp27:+.1f}% in 2027, with a wider downside than the US",
            "C.A.R. Southern California region median SFH price, seasonally adjusted (STL), $ thousand",
            SRC_NOTE, ytitle="$ thousand (nominal)")
save(fig, "forecast_fan_socal_price")

# Months' supply US + SoCal
fig = make_subplots(rows=1, cols=2, subplot_titles=("United States (Redfin)", "Southern California, 6 counties (Redfin)"),
                    horizontal_spacing=0.08)
fan(fig, "US", "months_supply", row=1, col=1)
fan(fig, "SoCal", "months_supply", row=1, col=2, showlegend=False)
ms_us27 = annual(paths[("Base", "US", "months_supply")], 2027, "mean")
ms_sc27 = annual(paths[("Base", "SoCal", "months_supply")], 2027, "mean")
ms_dir = "eases" if annual(paths[("Base", "US", "months_supply")], 2029, "mean") < float(nat.rf_months_supply.dropna().iloc[-1]) else "keeps rising"
base_layout(fig, f"Months' supply {ms_dir} only slowly in the base case: US {ms_us27:.1f}, SoCal {ms_sc27:.1f} in 2027; Bear stays higher",
            "Months of supply (inventory / monthly sales), SA; dashed = scenario forecasts, shaded = 80% interval",
            SRC_NOTE, ytitle="Months")
fig.update_layout(margin=dict(t=135), legend=dict(y=1.13))
save(fig, "forecast_fan_months_supply")

# Probabilities
fig = go.Figure(go.Bar(x=SCEN, y=[PROB[s] * 100 for s in SCEN], marker_color=[SCOL[s] for s in SCEN],
                       text=[f"{PROB[s]:.0%}" for s in SCEN], textposition="outside"))
base_layout(fig, f"Base case {PROB['Base']:.0%}, with the downside ({PROB['Bear']:.0%}) more likely than the upside ({PROB['Bull']:.0%})",
            "Scenario probabilities, %, from backtest dispersion x current leading indicators",
            SRC_NOTE, ytitle="Probability, %", height=460)
fig.update_yaxes(range=[0, 100])
save(fig, "forecast_probabilities", height=460)

# ----------------------------------------------------------------------------------------------
# 12. NOTES
# ----------------------------------------------------------------------------------------------


def g(scn, geo, m, yr):
    r = fc[(fc.scenario == scn) & (fc.geo == geo) & (fc.metric == m) & (fc.year == yr)].iloc[0]
    return r


def fmt(m, v):
    if m in ("sales", "inventory", "new_listings"):
        return f"{v / 1e6:.2f}M" if v > 1e6 else f"{v / 1e3:.0f}k"
    if m in ("price", "price_real"):
        return f"${v / 1e3:.0f}k"
    if m == "sales_nar_basis":
        return f"{v:.2f}M"
    if m == "sai":
        return f"{v:+.2f}"
    return f"{v:.1f}"


def tbl():
    mets = ["sales", "inventory", "months_supply", "dom", "price", "gap"] + (["sai"] if SAI_BRIDGE else [])
    lines = ["| Base p50 [p10-p90] | US 2027 | US 2029 | SoCal 2027 | SoCal 2029 |", "|---|---|---|---|---|"]
    for m in mets:
        cells = []
        for geo in ["US", "SoCal"]:
            for yr in (2027, 2029):
                r = g("Base", geo, m, yr)
                cells.append(f"{fmt(m, r.p50)} [{fmt(m, r.p10)}..{fmt(m, r.p90)}]")
        lines.append(f"| {m} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def scen_tbl():
    lines = ["| Scenario | Prob | Rate 27/28/29 | US unemp. 27/28/29 | US sales 2027 | US price 2028 | SoCal price 2028 |",
             "|---|---|---|---|---|---|---|"]
    for scn in SCEN:
        rr = "/".join(f"{g(scn, 'US', 'mort30', y).p50:.1f}" for y in YEARS)
        uu = "/".join(f"{g(scn, 'US', 'unrate', y).p50:.1f}" for y in YEARS)
        lines.append(f"| {scn} | {PROB[scn]:.0%} | {rr} | {uu} | {fmt('sales', g(scn, 'US', 'sales', 2027).p50)} | "
                     f"{fmt('price', g(scn, 'US', 'price', 2028).p50)} | {fmt('price', g(scn, 'SoCal', 'price', 2028).p50)} |")
    return "\n".join(lines)


h12 = summ[summ.horizon == 12]
bt_e = h12.pivot_table(index=["geo", "series"], columns="model", values="error").round(1)
bt_c = h12.pivot_table(index=["geo", "series"], columns="model", values="coverage80").round(0)
bt_lines = ["| h12 error | SARIMAX | ETS | Struct | Analog | Ensemble (cov80) |", "|---|---|---|---|---|---|"]
for (gg, ss), r in bt_e.iterrows():
    c = bt_c.loc[(gg, ss)]
    bt_lines.append(f"| {gg} {ss} | " + " | ".join("-" if pd.isna(r.get(m)) else f"{r.get(m):.1f}" for m in MODELS)
                    + f" | {r.get('ensemble'):.1f} ({c.get('ensemble'):.0f}%) |")
best = bt_e[MODELS].idxmin(axis=1).value_counts().to_dict()
best_txt = ", ".join(f"{k} {v}" for k, v in best.items())
an_worst = int((bt_e[MODELS].idxmax(axis=1) == "analog").sum())
n_an = int(bt_e["analog"].notna().sum())
cov_lo, cov_hi = bt_c["ensemble"].min(), bt_c["ensemble"].max()
mod_cov = h12[h12.model.isin(MODELS)].coverage80.median()
orc = h12[h12.model.isin(["sarimax", "structural"])].dropna(subset=["error_oracle_exog"])
orc_gain = float((orc.error - orc.error_oracle_exog).median())
sc = struct_coefs[("US", "sales")][0]
lock_coef = sc.get("lockin", np.nan)
nl_coef = struct_coefs[("US", "new_listings")][0].get("lockin", np.nan)
ind_txt = "; ".join(f"{k} {v:+.1f} ({s.lower()})" for k, v, s in ind_rows)
pend_yoy = IND["Pending sales YoY (%)"][0]
nl_yoy = IND["New listings YoY (%)"][0]
gap_now = nat.rf_gap.dropna().iloc[-1]
ms_now = nat.rf_months_supply.dropna().iloc[-1]
dropped = sorted({f"{k[0]} {k[1]} ({','.join(sorted(set(STRUCT_X) - set(v[0].index)))})" for k, v in struct_coefs.items()
                  if k[1] != "price" and set(STRUCT_X) - set(v[0].index)})
lc = LONG_COEF[("US", "sales")]
lcs = LONG_COEF[("SoCal", "sales")]
cmp_k = cmp[cmp.stance.isin(["more bullish", "more bearish", "in line"]) & ~cmp.org.str.startswith("Federal")
            & ~cmp.period.astype(str).str.contains("2026-12-31|2027-02-28")]
cmp_lines = ["| Org | Metric (geo) | Theirs | Ours | Stance |", "|---|---|---|---|---|"]
for r in cmp_k.itertuples():
    gtag = "US" if r.geography == "United States" else r.geography.replace(" (Zillow metro)", "")
    met = r.metric.split(",")[0].replace("Zillow Home Value Index (typical home value)", "ZHVI Nov26-Nov27")
    u = "%" if (r.units == "percent" and "rate" not in met and "unemployment" not in met) else ("M" if r.units == "million" else "")
    cmp_lines.append(f"| {r.org.split(' (')[0]} | {met} ({gtag}) | {r.their_value:g}{u} | {r.our_base:g}{u} | {r.stance} |")
n_bear_c = int((cmp_k.stance == "more bearish").sum())
n_bull_c = int((cmp_k.stance == "more bullish").sum())
s27u = pchg("US", "sales", how="sum")
s27s = pchg("SoCal", "sales", how="sum")
p27u = pchg("US", "price")
p27s = pchg("SoCal", "price")

SHORT = {"30y rate, 6-month change (pp)": "rate 6m chg", "Redfin gap, 3-month change (pp)": "gap 3m chg",
         "New listings YoY (%)": "new listings YoY", "Pending sales YoY (%)": "pendings YoY",
         "Unemployment rate, 12-month change (pp)": "unemployment 12m chg"}
ind_txt = ", ".join(f"{SHORT[k]} {v:+.1f} ({s.lower()})" for k, v, s in ind_rows)
def _cv(org, key):
    m = cmp_k[cmp_k.org.str.startswith(org) & cmp_k.metric.str.contains(key, regex=False)]
    return None if m.empty else m.iloc[0]


_parts = []
for lab, key, orgs, ourk in (("Sales % 2027", "sales, % change", ["Redfin", "NAR", "C.A.R."], "sales"),
                             ("Price % 2027", "price, % change", ["Redfin", "NAR", "C.A.R."], "price"),
                             ("ZHVI Nov-Nov %", "Zillow Home Value", ["Zillow"], None),
                             ("PMMS 2027", "mortgage rate", ["Redfin", "NAR", "C.A.R."], None)):
    bits = []
    for o in orgs:
        r = _cv(o, key)
        if r is not None:
            bits.append(f"{o}{' CA' if r.geography == 'California' else ''} {r.their_value:g}")
    if ourk:
        ours_s = f"ours US {pchg('US', ourk, how='sum' if ourk == 'sales' else 'mean'):+.1f}, SoCal {pchg('SoCal', ourk, how='sum' if ourk == 'sales' else 'mean'):+.1f}"
    else:
        r = _cv(orgs[0], key)
        ours_s = f"ours {r.our_base:g}"
    _parts.append(f"{lab}: " + ", ".join(bits) + f" ({ours_s})")
cons_txt = "; ".join(_parts)
orc_txt = f"changes error by {orc_gain:+.1f}pp (median)"

notes = f"""# Phase 4 forecast 2027-29: US and Southern California
Run 2026-12-17; data to Nov 2026 (C.A.R. Oct). Code `code/05_forecast.py`; tables `data/derived/forecast_*.csv`.

## Methods
- **Statistical:** SARIMAX(1,1,0) on log SA series (scenario rate and unemployment exogenous); damped-trend ETS. SoCal is STL-adjusted with data up to each origin only.
- **Structural:** AR(1)-error regressions on (i) **lock-in share**: NMDB loans with a rate below market minus 1pp (uniform buckets, >=6% = 6-8%; projected at the observed {Q_TURN*100:.1f}%/qtr decay; now {lockin_now:.0f}%); (ii) **log PTI**: P&I on 80% of the 12-month-lagged median price at PMMS / (private AHE x 173h), an index; (iii) unemployment. Price: 12-month growth on months' supply and unemployment. Wrong-signed regressors are dropped (mostly PTI, collinear with lock-in). US lock-in effect is small: {lock_coef:+.4f} on sales, {nl_coef:+.4f} on new listings (log-pts per pp).
- **Scenario overlay:** 2012-26 has no recession, so Bull/Bear deviations are half ensemble, half 1976-2019 elasticities (e.g. US new-home sales {lc['r0']+lc['r6']:+.3f} per rate pp, {lc['u0']+lc['u6']:+.3f} per unemployment pp).
- **CA insurance/tax drag:** no sourced data, so qualitative: wider SoCal bands and a Bear local job shock.
- **Analogs:** {A_LABEL['1982']}; {A_LABEL['1991']}; {A_LABEL['2010']}. Base = mean, Bull = 1982, Bear = 1991.
- **Ensemble:** inverse-error weights; bands = centred 10/90% backtest error quantiles (2029 scaled by sqrt horizon); rate bands = unconditional PMMS dispersion.

## Backtest (origins 2016-01..2024-06, 6-monthly; MAPE % of 12-month average; gap MAE pp)
{chr(10).join(bt_lines)}

No model dominates (best: {best_txt}); analogs are worst on {an_worst}/{n_an} series. Model 80% bands under-cover (median {mod_cov:.0f}%); ensemble leave-one-out coverage is {cov_lo:.0f}-{cov_hi:.0f}%, so true uncertainty is wider. Realised exogenous paths {orc_txt}.

## Scenarios
{scen_tbl()}

- **Base:** {SCN_ASSUME['Base']['story']}
- **Bull:** {SCN_ASSUME['Bull']['story']}
- **Bear:** {SCN_ASSUME['Bear']['story']} SoCal unemployment beta {SC_UR_BETA:.2f}.

Probabilities: {NONBASE:.0%} of backtest outcomes moved half-way to a Bull/Bear deviation (non-base mass), split by indicators: {ind_txt}.

{tbl()}

Sales = Redfin counts (x{NAR_RATIO:.3f} for NAR basis); SoCal price = C.A.R. regional SFH median; real prices (Nov-2026 $) in CSV. {SAI_NOTE}

## Triggers (data month)
- **Bull:** PMMS < 6.5% for 4 weeks by Jun 2027; pendings YoY > +5% for 3 months by May 2027 (now {pend_yoy:+.0f}%); new listings YoY > +5% by Jun 2027 (now {nl_yoy:+.0f}%); gap < 50% by Jul 2027 (now {gap_now:.0f}%).
- **Base:** PMMS 6.6-7.2% through Q2 2027; unemployment 4.0-4.4%; pendings YoY within ±5% by Apr 2027; months' supply 4.3-5.0 in Jun 2027 (now {ms_now:.1f}).
- **Bear:** unemployment (3-month avg) >= 4.6% by Jun 2027; SoCal unemployment +1pp YoY by Mar 2027; payrolls negative 2 of 3 months; pendings YoY < -10% through Mar 2027; gap > 80% by Apr 2027.

## Consensus (2027)
{cons_txt}. We are more bearish on {n_bear_c} of {len(cmp_k)} comparisons, mainly because of the weak late-2026 exit rate (pendings {pend_yoy:+.0f}% YoY at {RATE_DEC26:.2f}%). Fannie Mae, MBA, Realtor.com and UCLA are unverified and not compared.

## What would change my mind
1. Pendings positive YoY with rates > 7%: demand less rate-sensitive; raise sales.
2. New listings rising despite high rates: weaker lock-in; more inventory, softer prices.
3. PMMS < 6.5% via spread compression: shift weight to Bull.
4. Sub-4% loans paying off faster than {Q_TURN*100:.1f}%/qtr (NMDB): more unlock.
5. Unemployment ~4% through mid-2027 and a retreating gap: cut Bear.
6. Sourced CA insurance/tax cost data: quantify the CA drag.
"""
(OUT / "forecast_notes.md").write_text(notes)
print("words:", len(notes.split()))
print("DONE")
