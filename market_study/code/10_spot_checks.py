"""Phase 6 spot checks: re-read headline numbers straight from the raw downloads
(not from data/clean or data/derived) and compare them with the values the report states.

Run: python3 -I code/10_spot_checks.py  ->  data/derived/spot_checks.csv
"""
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived" / "spot_checks.csv"


def fred(sid):
    d = pd.read_csv(RAW / "fred" / f"{sid}.csv")
    d.columns = ["date", "value"]
    d["date"] = pd.to_datetime(d["date"])
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    return d.dropna().set_index("date")["value"]


def car_sheet(fname, col="CA"):
    x = pd.read_excel(RAW / "car" / "history" / fname, header=None)
    hdr = x.index[x.iloc[:, 0].astype(str).str.strip().eq("Mon-Yr")][0]
    x.columns = x.iloc[hdr]
    x = x.iloc[hdr + 1:]
    x = x[pd.to_datetime(x["Mon-Yr"], errors="coerce").notna()]
    s = pd.Series(pd.to_numeric(x[col], errors="coerce").values, index=pd.to_datetime(x["Mon-Yr"]))
    return s.dropna()


def redfin_bs(region_type, region, ptype="All Residential"):
    f = "country.csv" if region_type == "country" else "top_50_metros.csv"
    d = pd.read_csv(RAW / "redfin" / "data_center" / "buyers_and_sellers" / "monthly" / f)
    d = d[d["PROPERTY TYPE"].eq(ptype)]
    if region:
        d = d[d["REGION NAME"].eq(region)]
    d = d.assign(date=pd.to_datetime(d["PERIOD BEGIN"])).sort_values("date")
    return d.set_index("date")["SELLER-BUYER % DIFFERENCE"].astype(float)


checks = []


def check(cid, claim, stated, fn, tol, where):
    try:
        got = float(fn())
        ok = abs(got - stated) <= tol
        checks.append(dict(id=cid, claim=claim, stated=stated, recomputed_from_raw=round(got, 3),
                           tolerance=tol, result="PASS" if ok else "FAIL", raw_file=where))
    except Exception as e:  # record, never hide
        checks.append(dict(id=cid, claim=claim, stated=stated, recomputed_from_raw=np.nan,
                           tolerance=tol, result=f"ERROR: {e}"[:120], raw_file=where))


rb = "redfin/data_center/buyers_and_sellers/monthly/"
check(1, "Redfin US % more sellers than buyers, Nov 2026", 72.6,
      lambda: redfin_bs("country", None).loc["2026-11-01"], 0.05, rb + "country.csv")
check(2, "Redfin US % more sellers than buyers, Nov 2025", 46.4,
      lambda: redfin_bs("country", None).loc["2025-11-01"], 0.05, rb + "country.csv")
check(3, "Nov 2026 is the max of the Redfin US series (2013+)", 72.61,
      lambda: redfin_bs("country", None).max(), 0.01, rb + "country.csv")
check(4, "Redfin Riverside metro gap, Nov 2026", 93.63,
      lambda: redfin_bs("metro", "Riverside, CA metro area").loc["2026-11-01"], 0.01, rb + "top_50_metros.csv")
check(5, "Redfin San Diego metro gap, Nov 2026", 46.98,
      lambda: redfin_bs("metro", "San Diego, CA metro area").loc["2026-11-01"], 0.01, rb + "top_50_metros.csv")


def price_drop_share():
    d = pd.read_csv(RAW / "redfin" / "data_center" / "price_drops" / "monthly" / "country.csv")
    d = d[d["IS SEASONALLY ADJUSTED"].astype(str).str.lower().eq("true")]
    return d.loc[d["PERIOD BEGIN"].eq("2026-11-01"), "PERCENT ACTIVE WITH PRICE DROPS (%)"].iloc[0]


check(6, "Redfin share of actives with a price drop, Nov 2026 (SA)", 20.3, price_drop_share, 0.05,
      "redfin/data_center/price_drops/monthly/country.csv")
check(7, "NAR existing-home sales, Nov 2026 (M SAAR)", 3.49,
      lambda: fred("EXHOSLUSM495S").loc["2026-11-01"] / 1e6, 0.005, "fred/EXHOSLUSM495S.csv")


def nar_quoted(period, metric):
    q = pd.read_csv(RAW / "nar_history" / "quoted_figures.csv")
    q = q[q["period"].astype(str).eq(period) & q["metric"].str.contains(metric, case=False)]
    return pd.to_numeric(q["value"], errors="coerce").dropna().median()


def te_sales(month_end):
    raw = (RAW / "nar_history" / "github" / "te_existing_home_sales_vechenn.csv").read_text()
    return float(re.search(month_end + r"T00:00:00,(\d+)", raw).group(1)) / 1000  # thousands -> millions


check(8, "NAR existing-home sales, Jul 2010 (M SAAR, post-benchmark vintage)", 3.45,
      lambda: te_sales("2010-07-31"), 0.005, "nar_history/github/te_existing_home_sales_vechenn.csv")
check(8.1, "  same month, NAR first print (pre-benchmark, quoted) - context only", 3.83,
      lambda: nar_quoted("2010-07", "sales_saar_firstprint"), 0.005, "nar_history/quoted_figures.csv")
check(9, "30-yr mortgage rate, 1980–82 monthly-average peak (%)", 18.45,
      lambda: fred("MORTGAGE30US").loc["1980":"1982"].resample("MS").mean().max(), 0.01, "fred/MORTGAGE30US.csv")
check(10, "30-yr mortgage rate, 2022–26 monthly-average peak (%)", 7.62,
      lambda: fred("MORTGAGE30US").loc["2022":"2026"].resample("MS").mean().max(), 0.01, "fred/MORTGAGE30US.csv")
check(11, "US unemployment peak 1980–82 (%)", 10.8,
      lambda: fred("UNRATE").loc["1980":"1983"].max(), 0.01, "fred/UNRATE.csv")
check(12, "US unemployment peak 2006–12 (%)", 10.0,
      lambda: fred("UNRATE").loc["2006":"2012"].max(), 0.01, "fred/UNRATE.csv")
check(13, "New-home months' supply, worst 3-mo avg Jul 2007–Dec 2011", 11.6,
      lambda: fred("MSACSR").loc["2007-07":"2011-12"].rolling(3).mean().max(), 0.06, "fred/MSACSR.csv")
check(14, "New-home sales, worst 3-mo avg Jul 2007–Dec 2011 (k SAAR)", 289,
      lambda: fred("HSN1F").loc["2007-07":"2011-12"].rolling(3).mean().min(), 1.0, "fred/HSN1F.csv")


def nyfed_fc(q):
    d = pd.read_excel(RAW / "nyfed" / "hhd_c_report_2026q3.xlsx", sheet_name="Page 17 Data", header=None)
    d = d[d[0].astype(str).str.match(r"^\d\d:Q\d$")]
    return pd.Series(pd.to_numeric(d[1]).values, index=d[0].values)


check(15, "NY Fed new foreclosures, 2026Q3 (thousands)", 61.9, lambda: nyfed_fc(None).loc["26:Q3"], 0.05,
      "nyfed/hhd_c_report_2026q3.xlsx (Page 17)")
check(16, "NY Fed new foreclosures, 2008–11 worst quarter (thousands)", 566.2,
      lambda: nyfed_fc(None).loc[[k for k in nyfed_fc(None).index if k[:2] in ("08", "09", "10", "11")]].max(), 0.6,
      "nyfed/hhd_c_report_2026q3.xlsx (Page 17)")


def shiller_drawdown():
    x = pd.read_excel(RAW / "shiller" / "Fig3-1.xls", sheet_name="Data", header=None).iloc[7:, [0, 1]]
    x.columns = ["t", "v"]
    x = x.apply(pd.to_numeric, errors="coerce").dropna()
    x = x[x["t"] >= 1953]
    peak = x[(x.t >= 2004) & (x.t < 2009)].v.max()
    trough = x[(x.t >= 2009) & (x.t < 2014)].v.min()
    return (trough / peak - 1) * 100


check(17, "Shiller real home price drawdown, 2006 peak to 2012 trough (%)", -35.7, shiller_drawdown, 0.1,
      "shiller/Fig3-1.xls")
check(18, "C.A.R. California Unsold Inventory Index, max 1990–96 (3-mo avg, months)", 16.3,
      lambda: car_sheet("UnsoldInventoryIndexofExistingDetachedHomesHistoricalData.xlsx").rolling(3).mean().loc["1990":"1996"].max(), 0.05,
      "car/history/UnsoldInventoryIndex...xlsx")
check(19, "C.A.R. California Unsold Inventory Index, max 2006–12 (3-mo avg, months)", 15.2,
      lambda: car_sheet("UnsoldInventoryIndexofExistingDetachedHomesHistoricalData.xlsx").rolling(3).mean().loc["2006":"2012"].max(), 0.05,
      "car/history/UnsoldInventoryIndex...xlsx")
check(20, "C.A.R. California median days on market, max 2006–12 (3-mo avg)", 70,
      lambda: car_sheet("MedianTimeonMarketofExistingDetachedHomesHistoricalData.xlsx").rolling(3).mean().loc["2006":"2012"].max(), 0.5,
      "car/history/MedianTimeonMarket...xlsx")
check(21, "C.A.R. California median days on market, max 2022–26 (3-mo avg)", 36,
      lambda: car_sheet("MedianTimeonMarketofExistingDetachedHomesHistoricalData.xlsx").rolling(3).mean().loc["2022":"2026"].max(), 0.5,
      "car/history/MedianTimeonMarket...xlsx")


def nar_distress_peak():
    q = pd.read_csv(RAW / "nar_history" / "quoted_figures.csv")
    q = q[q["metric"].str.contains("distress", case=False)]
    return pd.to_numeric(q["value"], errors="coerce").max()


check(22, "NAR distressed share of sales, 2008–12 peak (%, quoted; report says ~40%)", 40.0, nar_distress_peak, 6.0,
      "nar_history/quoted_figures.csv")

df = pd.DataFrame(checks)
df.to_csv(OUT, index=False)
pd.set_option("display.width", 250, "display.max_colwidth", 70)
print(df[["id", "claim", "stated", "recomputed_from_raw", "result"]].to_string(index=False))
print(df.result.value_counts().to_dict())
