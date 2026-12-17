"""Phase 6 splice checks: where two sources (or two vintages) cover the same months,
measure how far apart they are. Output: data/derived/splice_checks.csv"""
import warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; C = ROOT / "data" / "clean"

def ser(f, series, geo=None, **kw):
    d = pd.read_parquet(C / f)
    d = d[d.series.eq(series)]
    if geo: d = d[d.geo.eq(geo)]
    for k, v in kw.items(): d = d[d[k].eq(v)]
    return d.groupby("date")["value"].mean()

rows = []
def compare(name, a, b, la, lb, note="", pp=False):
    j = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    if j.empty:
        rows.append(dict(check=name, a=la, b=lb, n_overlap=0, note="no overlap; " + note)); return
    d = (j.a - j.b) if pp else (j.a / j.b - 1) * 100
    rows.append(dict(check=name, a=la, b=lb, n_overlap=len(j), first=str(j.index.min().date()), last=str(j.index.max().date()),
                     unit="pp" if pp else "%", mean_diff=round(d.mean(), 2), max_abs_diff=round(d.abs().max(), 2),
                     corr=round(j.a.corr(j.b), 3) if len(j) > 2 else np.nan, note=note))

# 1 NAR: FRED vs NAR PDFs (c_) — same publisher, two channels
compare("NAR existing-home sales SAAR", ser("a_fred.parquet", "fred_nar_existing_sales"),
        ser("c_nar_monthly.parquet", "nar_sales_saar", "United States"), "FRED EXHOSLUSM495S", "NAR release PDFs (c_)")
compare("NAR months' supply", ser("a_fred.parquet", "fred_nar_months_supply"),
        ser("c_nar_monthly.parquet", "nar_months_supply", "United States"), "FRED HOSSUPUSM673N", "NAR release PDFs (c_)")
# 2 NAR history (f_) vs current channels: overlap expected to be none (f_ ends 2012)
compare("NAR sales: history (f_) vs FRED", ser("f_nar_history.parquet", "nar_sales_saar"),
        ser("a_fred.parquet", "fred_nar_existing_sales"),
        "f_nar_history (post-benchmark TE vintage)", "FRED (13 months)", "different eras; level comparison relies on NAR's Dec-2011 re-benchmark being carried in both")
compare("NAR months' supply 2006-10: total (f_, mixed vintages) vs Fed Board single-family (pre-benchmark)",
        ser("f_nar_history.parquet", "nar_months_supply"), ser("f_nar_history.parquet", "nar_sf_months_supply_frbsa"),
        "f_ nar_months_supply", "Fed Board SF months' supply", "different coverage (total vs single-family); gauges vintage/definition noise")
# 3 Census new-home months' supply: Census file vs FRED MSACSR
compare("New-home months' supply", ser("a_census.parquet", "census_nrs_months_supply_sa"),
        ser("a_fred.parquet", "fred_msacsr"),
        "Census NRS workbook", "FRED MSACSR")
# 4 C.A.R.: monthly releases (c_) vs historical workbooks (e_)
for s, lab in [("car_unsold_inventory_index_sfh", "UII"), ("car_median_price_sfh", "median price"), ("car_median_time_on_market_sfh", "days on market")]:
    for g in ["California", "Orange County, CA", "Los Angeles County, CA", "Riverside County, CA"]:
        compare(f"C.A.R. {lab}, {g}", ser("c_car_monthly.parquet", s, g), ser("e_car_history.parquet", s, g),
                "C.A.R. releases (c_)", "C.A.R. history workbook (e_)")
# 5 Redfin gap: quoted article figures vs Data Center CSV
q = pd.read_csv(ROOT / "data" / "raw" / "redfin" / "quoted_figures.csv")
q = q[q.metric.str.contains("seller", case=False) & q.geography.str.contains("United States|National|U.S.", case=False, regex=True)]
q = q.assign(date=pd.to_datetime(q.period, errors="coerce")).dropna(subset=["date"]).groupby("date").value.mean()
compare("Redfin US sellers-vs-buyers gap", q, ser("b_redfin_buyers_sellers.parquet", "rf_bs_seller_buyer_pct_difference", "United States"),
        "Redfin articles (quoted)", "Redfin Data Center CSV", "articles may quote NSA figures or earlier vintages; difference in percentage points", pp=True)
df = pd.DataFrame(rows)
df.to_csv(ROOT / "data" / "derived" / "splice_checks.csv", index=False)
pd.set_option("display.width", 250); print(df.drop(columns=["note"]).to_string(index=False))
