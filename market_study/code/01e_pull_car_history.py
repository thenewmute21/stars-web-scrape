"""01e_pull_car_history.py -- C.A.R. historical spreadsheets (SharePoint-hosted) -> tidy long format.

Follows code/CONVENTIONS.md.
  * Share links are taken from the saved C.A.R. pages in data/raw/car/*.html.
  * carorg.sharepoint.com anonymous share links need a cookie session: the first 302 sets a
    FedAuth guest cookie, and without it the redirect chain falls through to an Azure AD login.
    So we use one requests.Session per link and append download=1.
  * Raw files saved byte-for-byte to data/raw/car/history/ (cached unless --refresh).
  * Output: data/clean/e_car_history.parquet + .csv, data/sources_log_e.csv.

Run:  python3 -I code/01e_pull_car_history.py [--refresh] [--parse-only]
"""
from __future__ import annotations

import csv
import datetime as dt
import html as htmlmod
import json
import pathlib
import re
import sys
import time
import urllib.parse

import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "car"
HIST = RAW / "history"
CLEAN = ROOT / "data" / "clean"
LOG = ROOT / "data" / "raw" / "_logs" / "e.log"
UA = {"User-Agent": "Mozilla/5.0 (housing-research)"}
REFRESH = "--refresh" in sys.argv
PARSE_ONLY = "--parse-only" in sys.argv
VINTAGE = dt.date.today().isoformat()
PAGES = ["housingdata_page.html", "countysalesactivity_page.html", "haitraditional_page.html",
         "marketdata_page.html", "marketforecast_page.html"]
_last = [0.0]


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(url, status, nbytes, note=""):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{utcnow()}\t{status}\t{nbytes}\t{url}\t{note}\n")


def sp_get(url, retries=4):
    """GET a SharePoint share link with a fresh cookie session; retries + backoff + pacing + log."""
    for i in range(retries):
        wait = 1.0 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            s = requests.Session()
            s.headers.update(UA)
            r = s.get(url, timeout=180, allow_redirects=True)
            _last[0] = time.time()
            ctype = r.headers.get("content-type", "")
            log(url, r.status_code, len(r.content), f"final={r.url[:200]} ctype={ctype[:60]}")
            if r.status_code == 200 and "text/html" not in ctype:
                return r
            if r.status_code in (403, 404, 410):
                return r
        except Exception as e:  # noqa
            _last[0] = time.time()
            log(url, "ERR", 0, repr(e)[:200])
        time.sleep(2 ** i)
    return None


def share_links():
    """(page, link_text, url) for every carorg.sharepoint.com link in the saved pages (dedup by url)."""
    seen, out = set(), []
    for p in PAGES:
        f = RAW / p
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'href="(https://carorg\.sharepoint\.com[^"]+)"[^>]*>(.*?)</a>', t, re.S):
            url = htmlmod.unescape(m.group(1))
            txt = " ".join(htmlmod.unescape(re.sub("<[^>]+>", " ", m.group(2))).split())
            if url in seen:
                continue
            seen.add(url)
            out.append((p, txt, url))
    return out


def download_all():
    HIST.mkdir(parents=True, exist_ok=True)
    manifest_f = HIST / "_manifest.json"
    manifest = json.loads(manifest_f.read_text()) if manifest_f.exists() else {}
    for page, txt, url in share_links():
        rec = manifest.get(url)
        if rec and rec.get("file") and (HIST / rec["file"]).exists() and not REFRESH:
            continue
        dl = url + ("&" if "?" in url else "?") + "download=1"
        r = sp_get(dl)
        if r is None or r.status_code != 200:
            manifest[url] = {"page": page, "link_text": txt, "file": None,
                             "status": None if r is None else r.status_code, "retrieved_utc": utcnow()}
            continue
        name = None
        cd = r.headers.get("content-disposition", "")
        m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)', cd)
        if m:
            name = urllib.parse.unquote(m.group(1))
        if not name:
            name = urllib.parse.unquote(pathlib.PurePosixPath(urllib.parse.urlparse(r.url).path).name)
        name = re.sub(r"[^A-Za-z0-9._ &()-]", "_", name)
        (HIST / name).write_bytes(r.content)
        manifest[url] = {"page": page, "link_text": txt, "file": name, "status": 200, "bytes": len(r.content),
                         "final_url": r.url, "retrieved_utc": utcnow()}
    manifest_f.write_text(json.dumps(manifest, indent=1))
    return manifest


# ----------------------------------------------------------------------------------------------
# Parsing
# ----------------------------------------------------------------------------------------------
import io  # noqa: E402
import zipfile  # noqa: E402

import pandas as pd  # noqa: E402

COLS = ["date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa", "vintage"]
REGIONS = {
    "la metro": ("metro", "Los Angeles Metro Area (C.A.R. 5-county)"),
    "los angeles metropolitan area": ("metro", "Los Angeles Metro Area (C.A.R. 5-county)"),
    "central coast": ("metro", "Central Coast (C.A.R. region)"),
    "central valley": ("metro", "Central Valley (C.A.R. region)"),
    "far north": ("metro", "Far North (C.A.R. region)"),
    "inland empire": ("metro", "Inland Empire (C.A.R. region)"),
    "s.f. bay area": ("metro", "San Francisco Bay Area (C.A.R. region)"),
    "sf bay area": ("metro", "San Francisco Bay Area (C.A.R. region)"),
    "bay area": ("metro", "San Francisco Bay Area (C.A.R. region)"),
    "socal": ("metro", "Southern California (C.A.R. region)"),
    "so ca": ("metro", "Southern California (C.A.R. region)"),
    "southern california": ("metro", "Southern California (C.A.R. region)"),
    "ca": ("state", "California"), "ca*": ("state", "California"), "ca sfh (saar)": ("state", "California"),
    "ca condo/townhomes": ("state", "California"),
    "us": ("nation", "United States"),
    "la": ("county", "Los Angeles County, CA"),
    "contra-costa": ("county", "Contra Costa County, CA"),
    "mariposa/tuolumne": ("county", "Mariposa/Tuolumne Counties, CA (C.A.R. combined)"),
}
CA_COUNTIES = {c.lower() for c in [
    "Alameda", "Alpine", "Amador", "Butte", "Calaveras", "Colusa", "Contra Costa", "Del Norte", "El Dorado", "Fresno",
    "Glenn", "Humboldt", "Imperial", "Inyo", "Kern", "Kings", "Lake", "Lassen", "Los Angeles", "Madera", "Marin",
    "Mariposa", "Mendocino", "Merced", "Modoc", "Mono", "Monterey", "Napa", "Nevada", "Orange", "Placer", "Plumas",
    "Riverside", "Sacramento", "San Benito", "San Bernardino", "San Diego", "San Francisco", "San Joaquin",
    "San Luis Obispo", "San Mateo", "Santa Barbara", "Santa Clara", "Santa Cruz", "Shasta", "Sierra", "Siskiyou",
    "Solano", "Sonoma", "Stanislaus", "Sutter", "Tehama", "Trinity", "Tulare", "Tuolumne", "Ventura", "Yolo", "Yuba"]}


def geo_of(label):
    """Map a C.A.R. column/row label to (geo_level, geo); None if not a geography."""
    if label is None or (isinstance(label, float) and pd.isna(label)):
        return None
    k = " ".join(str(label).split()).strip().lower()
    if k in REGIONS:
        return REGIONS[k]
    if k in CA_COUNTIES:
        return ("county", " ".join(w.capitalize() for w in k.split()) + " County, CA")
    return None


def rec(date, freq, geo, series, value, units, sa):
    return dict(date=pd.Timestamp(date), freq=freq, geo_level=geo[0], geo=geo[1], source="CAR", series=series,
                value=float(value), units=units, sa=sa, vintage=VINTAGE)


def month_start(x):
    t = pd.to_datetime(x, errors="coerce")
    return None if pd.isna(t) else pd.Timestamp(t.year, t.month, 1)


# Each parsed block is tagged with origin + priority (lower wins when the same series/geo/date/freq appears twice).
BLOCKS = []   # (priority, origin_label, raw_file, DataFrame)


def add_block(prio, origin, raw_file, rows):
    if rows:
        BLOCKS.append((prio, origin, raw_file, pd.DataFrame(rows)))


# --- 1. Historical wide workbooks (1990+ monthly, all counties/regions) ---------------------------
HIST_WB = [
    # file, sheet, sfh series, condo series, units, scale, CA sa
    ("MedianPricesofExistingDetachedHomesHistoricalData.xlsx", 0, "car_median_price_sfh", "car_median_price_condo", "USD", 1, "NSA"),
    ("MedianTimeonMarketofExistingDetachedHomesHistoricalData.xlsx", 0, "car_median_time_on_market_sfh", "car_median_time_on_market_condo", "days", 1, "NSA"),
    ("UnsoldInventoryIndexofExistingDetachedHomesHistoricalData.xlsx", 0, "car_unsold_inventory_index_sfh", "car_unsold_inventory_index_condo", "months", 1, "NSA"),
    ("PercentChangeofSalesofExistingDetachedHomesHistoricalData.xlsx", 0, "car_sales_pct_chg_mom_sfh", "car_sales_pct_chg_mom_condo", "percent", 100, "SA"),
    ("PercentChangeofSalesofExistingDetachedHomesHistoricalData.xlsx", 1, "car_sales_pct_chg_yoy_sfh", "car_sales_pct_chg_yoy_condo", "percent", 100, "SA"),
]


def parse_hist_wide():
    for fname, sheet, ser, ser_condo, units, scale, ca_sa in HIST_WB:
        f = HIST / fname
        if not f.exists():
            continue
        d = pd.read_excel(f, sheet_name=sheet, header=None)
        hi = d.index[d.iloc[:, 0].astype(str).str.strip().eq("Mon-Yr")][0]
        hdr = d.iloc[hi].tolist()
        rows = []
        for _, r in d.iloc[hi + 1:].iterrows():
            dt_ = month_start(r.iloc[0]) if isinstance(r.iloc[0], (pd.Timestamp, dt.datetime)) else None
            if dt_ is None:
                continue
            for j, h in enumerate(hdr[1:], start=1):
                if not isinstance(h, str):
                    continue
                v = pd.to_numeric(r.iloc[j], errors="coerce")
                if pd.isna(v):
                    continue
                if h.strip().lower() == "condo":
                    g, s_, sa = ("state", "California"), ser_condo, "NSA"
                else:
                    g = geo_of(h)
                    if g is None:
                        print("  unmapped column", fname, h)
                        continue
                    s_ = ser
                    sa = ca_sa if g[1] == "California" else "NSA"
                rows.append(rec(dt_, "M", g, s_, v * scale, units, sa))
        add_block(1, f"{fname}[{sheet}]", fname, rows)


# --- 2. Historical HAI workbook (monthly 1991-2005, quarterly 2006Q1+) ----------------------------
def parse_hai_hist():
    fname = "Historical Housing Affordability Index.xlsx"
    f = HIST / fname
    if not f.exists():
        return
    d = pd.read_excel(f, header=None)
    hi = d.index[d.iloc[:, 0].astype(str).str.strip().eq("Month/QTR")][0]
    hdr = d.iloc[hi].tolist()
    rows = []
    for _, r in d.iloc[hi + 1:].iterrows():
        c0 = r.iloc[0]
        if isinstance(c0, (pd.Timestamp, dt.datetime)):
            date, freq = month_start(c0), "M"
        elif isinstance(c0, (int, float)) and not pd.isna(c0):
            yr, q = int(c0), int(round((c0 - int(c0)) * 10))
            if q not in (1, 2, 3, 4):
                continue
            date, freq = pd.Timestamp(yr, 3 * (q - 1) + 1, 1), "Q"
        else:
            continue
        for j, h in enumerate(hdr[1:], start=1):
            g = geo_of(h)
            v = pd.to_numeric(r.iloc[j], errors="coerce")
            if g is None or pd.isna(v):
                if g is None and isinstance(h, str):
                    print("  unmapped HAI column", h)
                continue
            rows.append(rec(date, freq, g, "car_hai_sfh", v * 100, "percent of households", "NSA"))
    add_block(1, fname, fname, rows)


# --- 3. Current-month snapshot workbooks (county x {cur, prior month, year ago}) ------------------
SNAP = {
    "SFH Sales & Price": [("car_median_price_sfh", "USD", 1, (1, 2, 4))],
    "SFH UII & MTM": [("car_unsold_inventory_index_sfh", "months", 1, (1, 2, 4)),
                      ("car_median_time_on_market_sfh", "days", 1, (6, 7, 9))],
    "SFH$sqft & SL Ratio": [("car_median_price_per_sqft_sfh", "USD per sq ft", 1, (1, 2, 4)),
                            ("car_sale_to_list_ratio_sfh", "percent (sale price / list price)", 100, (6, 7, 9))],
    "Condo Sales & Price": [("car_median_price_condo", "USD", 1, (1, 2, 4))],
    "Condo UII & MTM": [("car_unsold_inventory_index_condo", "months", 1, (1, 2, 4)),
                        ("car_median_time_on_market_condo", "days", 1, (6, 7, 9))],
    "Condo$sqft & SL Ratio": [("car_median_price_per_sqft_condo", "USD per sq ft", 1, (1, 2, 4)),
                              ("car_sale_to_list_ratio_condo", "percent (sale price / list price)", 100, (6, 7, 9))],
}
SNAP_PCT = {"SFH Sales & Price": "sfh", "Condo Sales & Price": "condo"}


def parse_snapshot():
    fname = "County Sales & Price Statistics (Public).xlsx"
    f = HIST / fname
    if f.exists():
        x = pd.ExcelFile(f)
        for sh in x.sheet_names:
            if sh not in SNAP:
                continue
            d = pd.read_excel(f, sheet_name=sh, header=None)
            cur = month_start(d.iat[4, 0])
            dates = {1: cur, 2: cur - pd.DateOffset(months=1), 4: cur - pd.DateOffset(years=1)}
            rows = []
            for _, r in d.iloc[6:].iterrows():
                g = geo_of(r.iloc[0])
                if g is None:
                    continue
                for ser, units, scale, cols in SNAP[sh]:
                    for pos, c in zip((1, 2, 4), cols):
                        v = pd.to_numeric(r.iloc[c], errors="coerce")
                        if not pd.isna(v):
                            rows.append(rec(dates[pos], "M", g, ser, v * scale, units, "NSA"))
                if sh in SNAP_PCT:
                    pt = SNAP_PCT[sh]
                    sa = "SA" if (pt == "sfh" and g[1] == "California") else "NSA"
                    for c, ser in ((8, f"car_sales_pct_chg_mom_{pt}"), (9, f"car_sales_pct_chg_yoy_{pt}")):
                        v = pd.to_numeric(r.iloc[c], errors="coerce")
                        if not pd.isna(v):
                            rows.append(rec(cur, "M", g, ser, v * 100, "percent", sa))
            add_block(4, f"{fname}[{sh}]", fname, rows)
    fname = "Traditional HAI (without pmt & income sheets).xlsx"
    f = HIST / fname
    if f.exists():
        d = pd.read_excel(f, header=None)
        hdr = [str(x).strip() for x in d.iloc[5].tolist()]

        def qd(s):
            m = re.match(r"Q(\d)(\d{4})", s)
            return pd.Timestamp(int(m.group(2)), 3 * (int(m.group(1)) - 1) + 1, 1)
        q_cur, q_prev, q_ya = qd(hdr[1]), qd(hdr[2]), qd(hdr[4])
        rows = []
        for _, r in d.iloc[6:].iterrows():
            lab = str(r.iloc[0]).strip()
            g = geo_of(lab)
            if g is None:
                continue
            pt = "condo" if "condo" in lab.lower() else "sfh"
            for c, q in ((1, q_cur), (2, q_prev), (4, q_ya)):
                v = pd.to_numeric(r.iloc[c], errors="coerce")
                if not pd.isna(v):
                    rows.append(rec(q, "Q", g, f"car_hai_{pt}", v, "percent of households", "NSA"))
            for c, ser, u in ((6, f"car_hai_median_price_{pt}", "USD"), (7, f"car_hai_monthly_payment_piti_{pt}", "USD"),
                              (8, f"car_hai_min_qualifying_income_{pt}", "USD")):
                v = pd.to_numeric(r.iloc[c], errors="coerce")
                if not pd.isna(v):
                    rows.append(rec(q_cur, "Q", g, ser, v, u, "NSA"))
        add_block(4, fname, fname, rows)


# --- 4. Data embedded in C.A.R. decks (pptx chart workbooks / chart caches) -----------------------
def emb_sheet(z, name):
    return pd.read_excel(io.BytesIO(z.read("ppt/embeddings/" + name)), header=None)


def date_rows(d, col0=0):
    """Yield (month_start, row) for rows whose first column is a date."""
    for _, r in d.iterrows():
        if isinstance(r.iloc[col0], (pd.Timestamp, dt.datetime)):
            yield month_start(r.iloc[col0]), r


OUTLOOK = [
    # embedded workbook, [(col, series, units, scale, geo, sa)]
    ("Microsoft_Excel_Worksheet.xlsx", [(1, "car_sales_saar_sfh", "units, SAAR", 1, ("state", "California"), "SA")]),
    ("Microsoft_Excel_Worksheet13.xlsx", [(4, "car_pending_sales_sfh", "units", 1, ("state", "California"), "NSA"),
                                          (7, "car_pending_sales_condo", "units", 1, ("state", "California"), "NSA"),
                                          (1, "car_pending_sales_pct_chg_yoy_sfh", "percent", 100, ("state", "California"), "NSA"),
                                          (2, "car_pending_sales_pct_chg_yoy_condo", "percent", 100, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet20.xlsx", [(1, "car_median_price_per_sqft_sfh", "USD per sq ft", 1, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet23.xlsx", [(1, "car_sale_to_list_ratio_sfh", "percent (sale price / list price)", 100, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet24.xlsx", [(1, "car_share_sold_above_asking_sfh", "percent of sales", 100, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet32.xlsx", [(1, "car_unsold_inventory_index_sfh", "months", 1, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet33.xlsx", [(1, "car_unsold_inventory_index_condo", "months", 1, ("state", "California"), "NSA")]),
    # Worksheet34 (regional UII 2009+) deliberately skipped: unrounded values that disagree with the
    # historical UII workbook in ~half of months; the workbook already covers those regions.
    ("Microsoft_Excel_Worksheet36.xlsx", [(1, "car_active_listings_sfh", "listings", 1, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet40.xlsx", [(1, "car_median_time_on_market_sfh", "days", 1, ("state", "California"), "NSA")]),
    ("Microsoft_Excel_Worksheet44.xlsx", [(1, "car_share_listings_price_reduced_sfh", "percent of active listings", 100, ("state", "California"), "NSA"),
                                          (2, "car_median_price_reduction_pct_sfh", "percent of list price", 100, ("state", "California"), "NSA")]),
]


def parse_decks():
    fname = "Monthly Housing Market Outlook.pptx"
    f = HIST / fname
    if f.exists():
        z = zipfile.ZipFile(f)
        for emb, specs in OUTLOOK:
            d = emb_sheet(z, emb)
            rows = []
            for date, r in date_rows(d):
                for col, ser, units, scale, g, sa in specs:
                    v = pd.to_numeric(r.iloc[col], errors="coerce") if col < len(r) else float("nan")
                    if not pd.isna(v):
                        rows.append(rec(date, "M", g, ser, v * scale, units, sa))
            add_block(2, f"{fname}::{emb}", fname, rows)
    # HAI deck: CA & US annual 1984-2015 (+ quarterly 2012Q1+, duplicate of the historical workbook)
    fname = "Traditional HAI Presentation.pptx"
    f = HIST / fname
    if f.exists():
        z = zipfile.ZipFile(f)
        d = emb_sheet(z, "Microsoft_Excel_Worksheet.xlsx")
        rows = []
        for _, r in d.iloc[1:].iterrows():
            lab = str(r.iloc[0]).strip()
            if re.fullmatch(r"\d{4}(\.0)?", lab):
                date, freq = pd.Timestamp(int(float(lab)), 1, 1), "A"
            elif re.fullmatch(r"Q\d \d{4}", lab):
                date, freq = pd.Timestamp(int(lab[3:]), 3 * (int(lab[1]) - 1) + 1, 1), "Q"
            else:
                continue
            for c, g in ((1, ("state", "California")), (2, ("nation", "United States"))):
                v = pd.to_numeric(r.iloc[c], errors="coerce")
                if not pd.isna(v):
                    rows.append(rec(date, freq, g, "car_hai_sfh", v * 100, "percent of households", "NSA"))
        add_block(2, f"{fname}::Microsoft_Excel_Worksheet.xlsx", fname, rows)
    # Forecast deck chart13: CA existing SFR sales SAAR by month, one series per year from 1979 (chart cache only)
    fname = "2026-10-07 REimagine Forecast.pptx"
    f = HIST / fname
    if f.exists():
        z = zipfile.ZipFile(f)
        x = z.read("ppt/charts/chart13.xml").decode("utf8")
        rows = []
        for s in re.findall(r"<c:ser>.*?</c:ser>", x, re.S):
            cat = re.search(r"<c:cat>(.*?)</c:cat>", s, re.S).group(1)
            val = re.search(r"<c:val>(.*?)</c:val>", s, re.S).group(1)
            cats = dict(re.findall(r'<c:pt idx="(\d+)"[^>]*>\s*<c:v>([^<]*)</c:v>', cat))
            for idx, v in re.findall(r'<c:pt idx="(\d+)"[^>]*>\s*<c:v>([^<]*)</c:v>', val):
                date = pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(float(cats[idx])))
                rows.append(rec(month_start(date), "M", ("state", "California"), "car_sales_saar_sfh",
                                float(v), "units, SAAR", "SA"))
        add_block(3, f"{fname}::chart13 cache", fname, rows)


def build():
    parse_hist_wide()
    parse_hai_hist()
    parse_snapshot()
    parse_decks()
    allb = []
    for prio, origin, raw, df in BLOCKS:
        df = df.copy()
        df["_prio"], df["_origin"], df["_raw"] = prio, origin, raw
        allb.append(df)
    full = pd.concat(allb, ignore_index=True)
    key = ["series", "geo", "date", "freq"]
    # internal consistency: same key from different files
    dup = full[full.duplicated(key, keep=False)]
    cons = []
    if len(dup):
        for (ser,), g in dup.groupby(["series"]):
            piv = g.pivot_table(index=["geo", "date", "freq"], columns="_origin", values="value", aggfunc="first")
            cols = list(piv.columns)
            for i in range(len(cols)):
                for j in range(i + 1, len(cols)):
                    both = piv[[cols[i], cols[j]]].dropna()
                    if len(both):
                        diff = (both[cols[i]] - both[cols[j]]).abs()
                        cons.append(dict(series=ser, a=cols[i], b=cols[j], n=len(both), max_abs_diff=diff.max(),
                                         n_diff_gt_0_5pct=int((diff > 0.005 * both[cols[i]].abs().clip(lower=1)).sum())))
    full = full.sort_values(key + ["_prio"]).drop_duplicates(key, keep="first")
    return full, pd.DataFrame(cons)


# ----------------------------------------------------------------------------------------------
# Outputs
# ----------------------------------------------------------------------------------------------
DESC = {
    "car_median_price_sfh": "Median sold price, existing single-family detached homes",
    "car_median_price_condo": "Median sold price, existing condos/townhomes",
    "car_median_time_on_market_sfh": "Median time on market (days), existing SFH",
    "car_median_time_on_market_condo": "Median time on market (days), existing condos/townhomes",
    "car_unsold_inventory_index_sfh": "Unsold Inventory Index (months' supply), existing SFH",
    "car_unsold_inventory_index_condo": "Unsold Inventory Index (months' supply), existing condos/townhomes",
    "car_sales_pct_chg_mom_sfh": "Sales of existing SFH, month-over-month % change (CA = SAAR-based)",
    "car_sales_pct_chg_yoy_sfh": "Sales of existing SFH, year-over-year % change (CA = SAAR-based)",
    "car_sales_pct_chg_mom_condo": "Sales of existing condos/townhomes, month-over-month % change",
    "car_sales_pct_chg_yoy_condo": "Sales of existing condos/townhomes, year-over-year % change",
    "car_sales_saar_sfh": "Existing SFH closed sales, seasonally adjusted annual rate",
    "car_hai_sfh": "Traditional Housing Affordability Index (share of households able to buy median SFH)",
    "car_hai_condo": "Traditional HAI for condos/townhomes",
    "car_hai_median_price_sfh": "Median SFH price used in the HAI (quarter)",
    "car_hai_median_price_condo": "Median condo price used in the HAI (quarter)",
    "car_hai_monthly_payment_piti_sfh": "Monthly PITI payment on median SFH in the HAI",
    "car_hai_monthly_payment_piti_condo": "Monthly PITI payment on median condo in the HAI",
    "car_hai_min_qualifying_income_sfh": "Minimum qualifying income for median SFH in the HAI",
    "car_hai_min_qualifying_income_condo": "Minimum qualifying income for median condo in the HAI",
    "car_median_price_per_sqft_sfh": "Median price per square foot, existing SFH",
    "car_median_price_per_sqft_condo": "Median price per square foot, existing condos/townhomes",
    "car_sale_to_list_ratio_sfh": "Median sales-price-to-list-price ratio, existing SFH",
    "car_sale_to_list_ratio_condo": "Median sales-price-to-list-price ratio, existing condos/townhomes",
    "car_share_sold_above_asking_sfh": "Share of existing SFH sales closing above asking price",
    "car_share_listings_price_reduced_sfh": "Share of SFH listings with a reduced price",
    "car_median_price_reduction_pct_sfh": "Median price reduction (% of list price) on reduced SFH listings",
    "car_active_listings_sfh": "Active listings, existing SFH (statewide count)",
    "car_pending_sales_sfh": "Pending sales, existing SFH (statewide count)",
    "car_pending_sales_condo": "Pending sales, existing condos/townhomes (statewide count)",
    "car_pending_sales_pct_chg_yoy_sfh": "Pending sales, existing SFH, year-over-year % change",
    "car_pending_sales_pct_chg_yoy_condo": "Pending sales, condos/townhomes, year-over-year % change",
}
PRIORITY_GEOS = ["California", "Southern California (C.A.R. region)", "Los Angeles County, CA", "Orange County, CA",
                 "San Diego County, CA", "Riverside County, CA", "San Bernardino County, CA", "Ventura County, CA"]


def write_outputs(full, cons):
    CLEAN.mkdir(parents=True, exist_ok=True)
    out = full[COLS].sort_values(["series", "geo_level", "geo", "freq", "date"]).reset_index(drop=True)
    out.to_parquet(CLEAN / "e_car_history.parquet", index=False)
    out.to_csv(CLEAN / "e_car_history.csv", index=False)
    man = json.loads((HIST / "_manifest.json").read_text()) if (HIST / "_manifest.json").exists() else {}
    url_of = {v["file"]: k for k, v in man.items() if v.get("file")}
    rows = []
    for (ser, freq, sa, units), g in full.groupby(["series", "freq", "sa", "units"]):
        raws = sorted(set(g["_raw"]))
        origins = sorted(set(g["_origin"]))
        geos = sorted(set(g["geo"]))
        geotxt = "; ".join(geos) if len(geos) <= 8 else f"{len(geos)} geos incl. " + "; ".join(
            [x for x in PRIORITY_GEOS if x in geos])
        rows.append(dict(source="CAR", series_id=ser, description=DESC.get(ser, ser),
                         url_or_endpoint=" | ".join(url_of.get(r, "") for r in raws),
                         pull_date_utc=VINTAGE, frequency=freq, units=units, sa=sa, geography=geotxt,
                         coverage_start=g["date"].min().date().isoformat(), coverage_end=g["date"].max().date().isoformat(),
                         raw_file=" | ".join("data/raw/car/history/" + r for r in raws),
                         notes="parsed from: " + " ; ".join(origins)))
    pd.DataFrame(rows).to_csv(ROOT / "data" / "sources_log_e.csv", index=False)
    cons.to_csv(ROOT / "data" / "raw" / "_logs" / "e_internal_consistency.csv", index=False)
    return out


def overlap_vs_c(out):
    """Compare e (historical files) with c (release-parsed) on identical series/geo/date/freq/sa."""
    res = []
    for cf in ["c_car_monthly.parquet", "c_car_hai_quarterly.parquet"]:
        f = CLEAN / cf
        if not f.exists():
            continue
        c = pd.read_parquet(f)
        c["date"] = pd.to_datetime(c["date"])
        j = out.merge(c, on=["series", "geo", "date", "freq", "sa"], suffixes=("_e", "_c"))
        for ser, g in j.groupby("series"):
            d = (g["value_e"] - g["value_c"]).abs()
            pri = g[g["geo"].isin(PRIORITY_GEOS)]
            dp = (pri["value_e"] - pri["value_c"]).abs()
            worst = g.loc[d.idxmax()]
            res.append(dict(series=ser, c_file=cf, n=len(g), n_exact=int((d < 1e-6).sum()),
                            max_abs_diff=round(float(d.max()), 4), median_abs_diff=round(float(d.median()), 4),
                            n_priority_geo=len(pri), max_abs_diff_priority_geo=round(float(dp.max()), 4) if len(pri) else None,
                            worst=f"{worst['geo']} {worst['date'].date()} e={worst['value_e']:g} c={worst['value_c']:g}",
                            start=g["date"].min().date().isoformat(), end=g["date"].max().date().isoformat()))
    r = pd.DataFrame(res)
    r.to_csv(ROOT / "data" / "raw" / "_logs" / "e_overlap_vs_c.csv", index=False)
    return r


if __name__ == "__main__":
    if not PARSE_ONLY:
        man = download_all()
        for u, rcd in man.items():
            print(rcd.get("status"), rcd.get("file"), "|", rcd.get("link_text"))
    full, cons = build()
    out = write_outputs(full, cons)
    ov = overlap_vs_c(out)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 70)
    print(len(out), "rows written")
    print(ov.to_string())
