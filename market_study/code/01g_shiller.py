"""Shiller long-run US real home price index (Irrational Exuberance Fig 3.1, updated by author). Annual 1890-1952, monthly 1953+."""
import json
import pandas as pd
from common import CLEAN, RAW, DERIVED
x = pd.read_excel(RAW / "shiller" / "Fig3-1.xls", sheet_name="Data", header=None).iloc[7:, [0, 1]]
x.columns = ["t", "value"]
x = x.dropna()
x = x[pd.to_numeric(x.t, errors="coerce").notna()]
x["t"] = x.t.astype(float); x["value"] = x.value.astype(float)
yr = x.t.astype(int); mo = ((x.t - yr) * 12).round().astype(int) + 1
x["date"] = pd.to_datetime(dict(year=yr, month=mo.clip(1, 12), day=1))
x["freq"] = ["A" if t < 1953 else "M" for t in x.t]
out = x.assign(geo_level="nation", geo="United States", source="Shiller (Irrational Exuberance Fig 3.1, updated)", series="shiller_real_hpi",
               units="index 1890=100, CPI-deflated", sa="NSA", vintage="file last saved 2026-12-04")[
    ["date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa", "vintage"]]
out.to_parquet(CLEAN / "g_shiller.parquet", index=False)
s = out.set_index("date")["value"]
m = s.loc["1953":]
dd = m / m.cummax() - 1
res = {"latest": [str(m.index[-1].date()), float(m.iloc[-1])], "peak_2006": [str(m.loc["2004":"2008"].idxmax().date()), float(m.loc["2004":"2008"].max())],
       "trough_after_2006": [str(m.loc["2008":"2013"].idxmin().date()), float(m.loc["2008":"2013"].min())],
       "drawdown_2006_2012_pct": float((m.loc["2008":"2013"].min() / m.loc["2004":"2008"].max() - 1) * 100),
       "peak_2022": [str(m.loc["2021":].idxmax().date()), float(m.loc["2021":].max())],
       "current_drawdown_from_2022_peak_pct": float((m.iloc[-1] / m.loc["2021":].max() - 1) * 100),
       "latest_vs_long_run_1890_1999_avg_pct": float((m.iloc[-1] / s.loc[:"1999"].mean() - 1) * 100),
       "max_drawdown_since_1953_pct": float(dd.min() * 100), "max_drawdown_month": str(dd.idxmin().date())}
(DERIVED / "shiller_summary.json").write_text(json.dumps(res, indent=1))
pd.DataFrame([dict(source="Shiller", series_id="shiller_real_hpi", description="US real home price index 1890+, Irrational Exuberance Fig 3.1 (updated by author)",
                   url_or_endpoint="https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/downloads/542667ff-7ccf-4063-9b81-710da366c3a7/Fig3-1%20(1).xls (linked from shillerdata.com)",
                   pull_date_utc="2026-12-17", frequency="A (1890-1952), M (1953+)", units="index 1890=100 (real)", sa="NSA", geography="United States",
                   coverage_start=str(s.index.min().date()), coverage_end=str(s.index.max().date()), raw_file="data/raw/shiller/Fig3-1.xls",
                   notes="Columns A-B of sheet Data; monthly from 1953 splices S&P CoreLogic Case-Shiller (author's construction)")]).to_csv(
    CLEAN.parent / "sources_log_g.csv", index=False)
print(json.dumps(res, indent=1))
