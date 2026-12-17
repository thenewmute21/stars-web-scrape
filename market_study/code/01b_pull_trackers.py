#!/usr/bin/env python3
"""01b_pull_trackers.py -- listing-market trackers (agent prefix `b`).

Pulls, byte-for-byte into data/raw/, and tidies into data/clean/b_*.parquet (+ CSV twin):

  1. Realtor.com research data (econdata S3 bucket): Core inventory metrics History files
     (Country/State/Metro/County/Zip) and Hotness History files (Metro/County/Zip).
  2. Redfin Data Center downloads (redfin-public-data S3 bucket, `redfin_data_center/` prefix
     discovered from https://www.redfin.com/news/data-center/downloads/ page source + index.json):
     Housing Market Tracker (monthly + weekly), Price Drops, Contract Cancellations,
     Delistings/Relistings, Property Types, Redfin HPI, Balance of Power: Buyers & Sellers.
  3. Redfin news articles on the "sellers vs buyers" gap (WordPress REST API on www.redfin.com),
     saved to data/raw/redfin/articles/; published figures extracted verbatim to
     data/raw/redfin/quoted_figures.csv.
  4. Zillow Research public CSVs (files.zillowstatic.com): ZHVI tiers/types, market metrics, ZORI,
     new construction.  Wide -> long.

Geography is filtered to: United States, California, SoCal metros, the six SoCal counties
(LA, Orange, San Diego, Riverside, San Bernardino, Ventura) and the ZIPs / cities inside them.

No values are typed by hand; every value comes from a downloaded file or from verbatim text in a
downloaded Redfin article.  No seasonal adjustment, no splicing.

Usage:  python3 -I code/01b_pull_trackers.py [--refresh] [--steps zillow,redfin,realtor,pages,articles]
        python3 -I code/01b_pull_trackers.py --steps docs     # merge per-step source logs -> data/sources_log_b.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html as htmlmod
import io
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

# ----------------------------------------------------------------------------------------------
# Paths / constants
# ----------------------------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
DATA = ROOT / "data"
LOGDIR = RAW / "_logs"
LOGFILE = LOGDIR / "b.log"
UA = "Mozilla/5.0 (housing-research)"
TIMEOUT = 180
RETRIES = 4
PACE_S = 1.0
VINTAGE = dt.datetime.now(dt.timezone.utc).date().isoformat()

RDC_BASE = "https://econdata.s3-us-west-2.amazonaws.com/Reports"
RF_S3 = "https://redfin-public-data.s3.us-west-2.amazonaws.com/redfin_data_center"
RF_NEWS = "https://www.redfin.com/news"
ZW_BASE = "https://files.zillowstatic.com/research/public_csvs"

SOCAL_FIPS = {
    "06037": "Los Angeles County, CA",
    "06059": "Orange County, CA",
    "06073": "San Diego County, CA",
    "06065": "Riverside County, CA",
    "06071": "San Bernardino County, CA",
    "06111": "Ventura County, CA",
}
SOCAL_COUNTY_NAMES = set(SOCAL_FIPS.values())
SOCAL_COUNTY_SHORT = {v.replace(", CA", "") for v in SOCAL_FIPS.values()}  # "Los Angeles County"
# Realtor.com CBSA codes (2023 OMB delineation)
RDC_CBSA = {"31080", "40140", "41740", "37100"}
# Redfin uses metro divisions where they exist (LA-Long Beach-Glendale vs Anaheim-Santa Ana-Irvine).
RF_METROS = {
    "Los Angeles, CA metro area",
    "Anaheim, CA metro area",
    "Riverside, CA metro area",
    "San Diego, CA metro area",
    "Oxnard, CA metro area",
}
RF_RHPI_METROS = {m.replace(" metro area", "") for m in RF_METROS}
ZW_METROS = {"Los Angeles, CA", "Riverside, CA", "San Diego, CA", "Oxnard, CA"}
PRIORITY_CITIES = [
    "Rancho Santa Margarita", "Mission Viejo", "Irvine", "Lake Forest", "Laguna Niguel",
    "Ladera Ranch", "San Clemente", "Dana Point", "Laguna Hills", "Aliso Viejo", "Coto de Caza",
]
PRIORITY_ZIPS = ["92688", "92679"]

OUT_COLS = ["date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa", "vintage"]

SOURCES_LOG: list[dict] = []
GAPS: list[str] = []


# ----------------------------------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------------------------------
class Fetcher:
    def __init__(self, refresh: bool):
        self.refresh = refresh
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self._last = 0.0
        LOGDIR.mkdir(parents=True, exist_ok=True)

    def _log(self, url, status, nbytes, note=""):
        with open(LOGFILE, "a") as fh:
            fh.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\t{url}\t{status}\t{nbytes}\t{note}\n")

    def _pace(self):
        wait = PACE_S - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def get(self, url: str, dest: Path | None = None, params: dict | None = None,
            cache: bool = True, retries: int = RETRIES) -> tuple[int, Path | bytes | None]:
        """GET url.  With dest: stream to file (skip if cached).  Returns (status, path|bytes|None)."""
        if dest is not None and cache and dest.exists() and dest.stat().st_size > 0 and not self.refresh:
            self._log(url, "cached", dest.stat().st_size, str(dest.relative_to(ROOT)))
            return 200, dest
        last_err = None
        for attempt in range(retries):
            self._pace()
            try:
                r = self.s.get(url, params=params, timeout=TIMEOUT, stream=dest is not None)
                if r.status_code in (429,) or r.status_code >= 500:
                    last_err = f"HTTP {r.status_code}"
                    self._log(r.url, r.status_code, 0, f"retry {attempt + 1}")
                    time.sleep(2 ** (attempt + 1))
                    continue
                if r.status_code != 200:
                    self._log(r.url, r.status_code, len(r.content or b""), "not ok")
                    return r.status_code, None
                if dest is None:
                    self._log(r.url, 200, len(r.content))
                    return 200, r.content
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(dest.suffix + ".part")
                n = 0
                with open(tmp, "wb") as fh:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        fh.write(chunk)
                        n += len(chunk)
                exp = r.headers.get("Content-Length")
                if exp is not None and int(exp) != n:
                    raise IOError(f"short read {n} != {exp}")
                tmp.replace(dest)
                self._log(r.url, 200, n, str(dest.relative_to(ROOT)))
                return 200, dest
            except Exception as e:  # network error -> retry with backoff
                last_err = repr(e)
                self._log(url, "error", 0, f"{last_err} retry {attempt + 1}")
                time.sleep(2 ** (attempt + 1))
        self._log(url, "failed", 0, str(last_err))
        return -1, None


# ----------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------
def snake(s: str) -> str:
    s = s.lower().replace("%", "pct").replace("sq.ft.", "sqft").replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def month_start(x) -> pd.Series:
    d = pd.to_datetime(x)
    return d.dt.to_period("M").dt.to_timestamp()


def add_source(**kw):
    row = {k: "" for k in ["source", "series_id", "description", "url_or_endpoint", "pull_date_utc",
                           "frequency", "units", "sa", "geography", "coverage_start", "coverage_end",
                           "raw_file", "notes"]}
    row.update({k: ("" if v is None else str(v)) for k, v in kw.items()})
    row["pull_date_utc"] = row["pull_date_utc"] or VINTAGE
    SOURCES_LOG.append(row)


def gap(msg: str):
    print("GAP:", msg)
    GAPS.append(msg)


def finalize(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["value"] = pd.to_numeric(df["value"], errors="coerce").astype(float)
    df = df.dropna(subset=["value"])
    df["date"] = pd.to_datetime(df["date"])
    df["vintage"] = VINTAGE
    df = df[OUT_COLS]
    key = ["date", "freq", "geo_level", "geo", "source", "series", "sa"]
    dup = df.duplicated(key, keep=False)
    if dup.any():
        # identical duplicates are dropped silently; conflicting ones are reported
        d2 = df[dup].drop_duplicates(key + ["value"])
        conflicts = d2.duplicated(key, keep=False).sum()
        if conflicts:
            print(f"  WARNING: {conflicts} conflicting duplicate rows (kept first)")
        df = df.drop_duplicates(key, keep="first")
    return df.sort_values(["source", "geo_level", "geo", "series", "sa", "date"]).reset_index(drop=True)


def write_clean(df: pd.DataFrame, name: str):
    CLEAN.mkdir(parents=True, exist_ok=True)
    df = finalize(df)
    p = CLEAN / f"b_{name}.parquet"
    df.to_parquet(p, index=False)
    df.to_csv(CLEAN / f"b_{name}.csv", index=False, date_format="%Y-%m-%d")
    print(f"  wrote {p.relative_to(ROOT)}: {len(df):,} rows, {df['series'].nunique()} series, "
          f"{df['date'].min().date()}..{df['date'].max().date()}")
    return df


def coverage_summary(df: pd.DataFrame, by=("source", "geo_level")):
    if df.empty:
        return
    g = df.groupby(list(by)).agg(n=("value", "size"), geos=("geo", "nunique"), series=("series", "nunique"),
                                 start=("date", "min"), end=("date", "max"))
    print(g.to_string())


# ----------------------------------------------------------------------------------------------
# Geography crosswalk (from Zillow ZIP & City ZHVI files -- they carry CountyName)
# ----------------------------------------------------------------------------------------------
def zillow_xwalk(f: Fetcher) -> tuple[pd.DataFrame, pd.DataFrame]:
    zdir = RAW / "zillow"
    zp = zdir / "zhvi" / "Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
    cp = zdir / "zhvi" / "City_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
    for p in (zp, cp):
        f.get(f"{ZW_BASE}/zhvi/{p.name}", p)
    meta = ["RegionID", "RegionName", "RegionType", "State", "City", "Metro", "CountyName"]
    z = pd.read_csv(zp, usecols=lambda c: c in meta, dtype={"RegionName": str})
    z = z[(z["State"] == "CA") & z["CountyName"].isin(SOCAL_COUNTY_SHORT)].copy()
    z["zip"] = z["RegionName"].str.zfill(5)
    c = pd.read_csv(cp, usecols=lambda c: c in meta + ["StateName"])
    c = c[(c["State"] == "CA") & c["CountyName"].isin(SOCAL_COUNTY_SHORT)].copy()
    return z, c


# ----------------------------------------------------------------------------------------------
# 1. Realtor.com
# ----------------------------------------------------------------------------------------------
RDC_CORE_LEVELS = [
    ("Country", "nation"), ("State", "state"), ("Metro", "metro"), ("County", "county"), ("Zip", "zip"),
]
RDC_HOT_LEVELS = [("Country", "nation"), ("State", "state"), ("Metro", "metro"), ("County", "county"),
                  ("Zip", "zip")]
RDC_UNITS = {
    "median_listing_price": "USD", "active_listing_count": "count", "median_days_on_market": "days",
    "new_listing_count": "count", "price_increased_count": "count", "price_increased_share": "share (0-1)",
    "price_reduced_count": "count", "price_reduced_share": "share (0-1)", "pending_listing_count": "count",
    "median_listing_price_per_square_foot": "USD per sqft", "median_square_feet": "sqft",
    "average_listing_price": "USD", "total_listing_count": "count", "pending_ratio": "ratio",
    "quality_flag": "flag (0/1)",
    "hh_rank": "rank", "hotness_rank": "rank", "hotness_score": "score (0-100)",
    "supply_score": "score (0-100)", "demand_score": "score (0-100)",
    "median_dom_vs_us": "days vs US", "page_view_count_per_property_vs_us": "ratio vs US",
    "median_listing_price_vs_us": "ratio vs US", "HouseholdRank": "rank",
}


def pull_realtor(f: Fetcher, socal_zips: set[str]):
    print("== Realtor.com")
    out = []
    rdir = RAW / "realtor"
    for kind, levels, sub in (("Core", RDC_CORE_LEVELS, "Core"), ("Hotness", RDC_HOT_LEVELS, "Hotness")):
        for lvl, geo_level in levels:
            fn = f"RDC_Inventory_{kind}_Metrics_{lvl}_History.csv"
            url = f"{RDC_BASE}/{sub}/{fn}"
            dest = rdir / fn
            st, p = f.get(url, dest)
            if st != 200:
                gap(f"Realtor.com {kind} {lvl} History ({url}): HTTP {st} -- not available from the public "
                    f"S3 bucket. Substitute: none at this level (use Core file for DOM / listing metrics).")
                continue
            key_col = {"Country": "country", "State": "state", "Metro": "cbsa_code", "County": "county_fips",
                       "Zip": "postal_code"}[lvl]
            parts = []
            for ch in pd.read_csv(p, dtype={key_col: str, "month_date_yyyymm": str}, chunksize=500_000,
                                  low_memory=False):
                if lvl == "State":
                    ch = ch[ch["state"] == "California"]
                elif lvl == "Metro":
                    ch = ch[ch["cbsa_code"].isin(RDC_CBSA)]
                elif lvl == "County":
                    ch["county_fips"] = ch["county_fips"].str.zfill(5)
                    ch = ch[ch["county_fips"].isin(SOCAL_FIPS)]
                elif lvl == "Zip":
                    ch["postal_code"] = ch["postal_code"].str.zfill(5)
                    ch = ch[ch["postal_code"].isin(socal_zips)]
                parts.append(ch)
            d = pd.concat(parts, ignore_index=True)
            d = d[d["month_date_yyyymm"].str.fullmatch(r"\d{6}")]  # drop footnote rows
            if lvl == "Country":
                d["geo"] = "United States"
            elif lvl == "State":
                d["geo"] = "California"
            elif lvl == "Metro":
                d["geo"] = d["cbsa_title"]
            elif lvl == "County":
                d["geo"] = d["county_fips"].map(SOCAL_FIPS)
            else:
                d["geo"] = d["postal_code"]
            vals = [c for c in d.columns if c in RDC_UNITS and c != "HouseholdRank"]
            vals = [c for c in vals if not (c.endswith("_mm") or c.endswith("_yy"))]
            m = d.melt(id_vars=["month_date_yyyymm", "geo"], value_vars=vals, var_name="var", value_name="value")
            m["date"] = pd.to_datetime(m["month_date_yyyymm"], format="%Y%m")
            pre = "rdc_" if kind == "Core" else "rdc_hot_"
            m["series"] = pre + m["var"]
            m["units"] = m["var"].map(RDC_UNITS)
            m["freq"] = "M"
            m["geo_level"] = geo_level
            m["source"] = "Realtor.com"
            m["sa"] = "NSA"
            out.append(m)
            add_source(source="Realtor.com", series_id=f"{fn} ({', '.join(vals)})",
                       description=f"Realtor.com {kind} inventory metrics, {lvl} history; level columns only "
                                   f"(_mm/_yy change columns dropped)",
                       url_or_endpoint=url, frequency="M", units="see dict_b.md", sa="NSA",
                       geography={"Country": "United States", "State": "California",
                                  "Metro": "CBSA 31080,40140,41740,37100", "County": "FIPS " + ",".join(SOCAL_FIPS),
                                  "Zip": f"{d['geo'].nunique()} ZIPs in 6 SoCal counties"}[lvl],
                       coverage_start=m["date"].min().date() if len(m) else "",
                       coverage_end=m["date"].max().date() if len(m) else "",
                       raw_file=str(dest.relative_to(ROOT)),
                       notes="ZIP filter uses Zillow ZIP->county crosswalk + Redfin SoCal-metro ZIPs" if lvl == "Zip" else "")
            print(f"  {fn}: {len(d):,} rows kept, {d['geo'].nunique()} geos")
    if out:
        df = pd.concat(out, ignore_index=True)
        df = write_clean(df, "realtor")
        coverage_summary(df)


# ----------------------------------------------------------------------------------------------
# 2. Redfin Data Center
# ----------------------------------------------------------------------------------------------
# (path, dataset-prefix, geo_level)
RF_FILES = [
    ("buyers_and_sellers/monthly/country.csv", "rf_bs", "nation"),
    ("buyers_and_sellers/monthly/top_50_metros.csv", "rf_bs", "metro"),
    ("buyers_and_sellers/monthly/all_census_regions.csv", "rf_bs", "census_region"),  # raw only
    ("housing_market/monthly/country.csv", "rf", "nation"),
    ("housing_market/monthly/all_states.csv", "rf", "state"),
    ("housing_market/monthly/all_metros.csv", "rf", "metro"),
    ("housing_market/monthly/all_counties.csv", "rf", "county"),
    ("housing_market/monthly/all_cities.csv", "rf", "city"),
    ("housing_market/monthly/all_zips.csv", "rf", "zip"),
    ("housing_market/weekly/country.csv", "rf", "nation"),
    ("housing_market/weekly/all_metros.csv", "rf", "metro"),
    ("price_drops/monthly/country.csv", "rf_pd", "nation"),
    ("price_drops/monthly/all_states.csv", "rf_pd", "state"),
    ("price_drops/monthly/all_metros.csv", "rf_pd", "metro"),
    ("price_drops/monthly/all_counties.csv", "rf_pd", "county"),
    ("price_drops/monthly/all_cities.csv", "rf_pd", "city"),
    ("price_drops/monthly/all_zips.csv", "rf_pd", "zip"),
    ("price_drops/weekly/country.csv", "rf_pd", "nation"),
    ("price_drops/weekly/all_metros.csv", "rf_pd", "metro"),
    ("contract_cancellations/monthly/country.csv", "rf_cc", "nation"),
    ("contract_cancellations/monthly/all_states.csv", "rf_cc", "state"),
    ("contract_cancellations/monthly/all_metros.csv", "rf_cc", "metro"),
    ("contract_cancellations/monthly/all_counties.csv", "rf_cc", "county"),
    ("contract_cancellations/weekly/country.csv", "rf_cc", "nation"),
    ("contract_cancellations/weekly/all_metros.csv", "rf_cc", "metro"),
    ("delistings_relistings/monthly/country.csv", "rf_dl", "nation"),
    ("delistings_relistings/monthly/all_states.csv", "rf_dl", "state"),
    ("delistings_relistings/monthly/all_metros.csv", "rf_dl", "metro"),
    ("delistings_relistings/monthly/all_counties.csv", "rf_dl", "county"),
    ("delistings_relistings/weekly/country.csv", "rf_dl", "nation"),
    ("delistings_relistings/weekly/all_metros.csv", "rf_dl", "metro"),
    ("property_types/monthly/country.csv", "rf_pt", "nation"),
    ("property_types/monthly/all_states.csv", "rf_pt", "state"),
    ("property_types/monthly/all_metros.csv", "rf_pt", "metro"),
    ("property_types/monthly/all_counties.csv", "rf_pt", "county"),
    ("rhpi/monthly/country.csv", "rf_rhpi", "nation"),
    ("rhpi/monthly/all_metros.csv", "rf_rhpi", "metro"),
]
RF_ID_COLS = {"LAST UPDATED", "FREQUENCY", "PERIOD BEGIN", "PERIOD END", "REGION ID", "REGION TYPE",
              "REGION NAME", "IS SEASONALLY ADJUSTED", "METRO", "PROPERTY TYPE", "BALANCE OF POWER",
              "PRICE BUCKET"}
PTYPE_SHORT = {"All Residential": "", "Single Family Residential": "sfr", "Condo/Co-op": "condo",
               "Townhouse": "townhouse", "Multi-Family (2-4 Units)": "mf2to4"}
FREQ_SUFFIX = {"Monthly": "", "Rolling 3 Months": "_roll3m", "Weekly": "_4wk"}


def rf_col_meta(col: str) -> tuple[str, str, str | None]:
    """'MEDIAN SALE PRICE NSA ($)' -> ('median_sale_price', 'USD', 'NSA')."""
    m = re.match(r"^(.*?)\s*(\(([^)]*)\))?$", col.strip())
    base, unit_tok = m.group(1), (m.group(3) or "")
    toks = base.split()
    sa = None
    if "NSA" in toks:
        sa = "NSA"
    elif "SA" in toks:
        sa = "SA"
    base = " ".join(t for t in toks if t not in ("NSA", "SA"))
    u = unit_tok.lower()
    if u == "$":
        units = "USD per sqft" if "SQ.FT." in base else "USD"
    elif u == "%":
        units = "percent"
    elif u == "days":
        units = "days"
    elif "MONTHS OF SUPPLY" in base:
        units = "months"
    elif "RATIO" in base:
        units = "ratio"
    elif "INDEX" in base:
        units = "index"
    else:
        units = "count"
    return snake(base), units, sa


def rf_geo_filter(df: pd.DataFrame, geo_level: str, socal_cities: set[str]) -> pd.DataFrame:
    rn = df["REGION NAME"].astype(str)
    if geo_level == "nation":
        return df
    if geo_level == "state":
        return df[rn == "California"]
    if geo_level == "metro":
        return df[rn.isin(RF_METROS) | rn.isin(RF_RHPI_METROS)]
    if geo_level == "county":
        return df[rn.isin(SOCAL_COUNTY_NAMES)]
    if geo_level == "zip":
        return df[df["METRO"].isin(RF_METROS)]
    if geo_level == "city":
        return df[rn.isin(socal_cities)]
    return df.iloc[0:0]


def tidy_redfin_frame(d: pd.DataFrame, prefix: str, geo_level: str, default_sa: str | None) -> pd.DataFrame:
    vals = [c for c in d.columns if c not in RF_ID_COLS
            and not re.search(r"\b(MOM|YOY|WOW)\b", c)]
    has_sa = "IS SEASONALLY ADJUSTED" in d.columns
    has_pt = "PROPERTY TYPE" in d.columns
    ids = ["FREQUENCY", "PERIOD BEGIN", "PERIOD END", "REGION NAME"] + (["IS SEASONALLY ADJUSTED"] if has_sa else []) \
        + (["PROPERTY TYPE"] if has_pt else [])
    if "REGION ID" in d.columns and geo_level == "city":
        ids.append("REGION ID")
    m = d.melt(id_vars=ids, value_vars=vals, var_name="col", value_name="value")
    m["value"] = pd.to_numeric(m["value"], errors="coerce")
    m = m.dropna(subset=["value"])
    meta = {c: rf_col_meta(c) for c in vals}
    m["base"] = m["col"].map(lambda c: meta[c][0])
    m["units"] = m["col"].map(lambda c: meta[c][1])
    col_sa = m["col"].map(lambda c: meta[c][2])
    if has_sa:
        row_sa = m["IS SEASONALLY ADJUSTED"].astype(str).str.lower().map({"true": "SA", "false": "NSA"})
    else:
        row_sa = pd.Series(default_sa or "NSA", index=m.index)
    m["sa"] = col_sa.fillna(row_sa)
    fq = m["FREQUENCY"].astype(str)
    m["freq"] = fq.map({"Monthly": "M", "Rolling 3 Months": "M", "Weekly": "W"}).fillna("M")
    suffix = fq.map(FREQ_SUFFIX).fillna("_" + fq.map(snake))
    pt = m["PROPERTY TYPE"].map(lambda x: PTYPE_SHORT.get(x, snake(str(x)))) if has_pt else pd.Series("", index=m.index)
    pt = pt.where(pt == "", "_" + pt)
    m["series"] = prefix + pt + "_" + m["base"] + suffix
    # date: month-start of the (last) month for monthly & rolling-3-month windows; period end for weekly
    pend = pd.to_datetime(m["PERIOD END"])
    m["date"] = pend.where(m["freq"] == "W", pend.dt.to_period("M").dt.to_timestamp())
    rn = m["REGION NAME"].astype(str)
    if geo_level == "nation":
        m["geo"] = "United States"
    elif geo_level == "zip":
        m["geo"] = rn.str.extract(r"(\d{5})")[0]
    else:
        m["geo"] = rn
    m["geo_level"] = geo_level
    m["source"] = "Redfin"
    return m


RF_PAGES = ["data-center", "data-center/downloads", "data-center/methodology", "data-center/buyers-sellers",
            "data-center/housing-market", "data-center-metrics-definitions"]
RF_METRO_XWALK = f"{RF_NEWS}/wp-content/uploads/2026/08/metro_county_mapping_all-metro_county_mapping_all.csv"


def pull_redfin_pages(f: Fetcher):
    """Data-center pages (discovery evidence, methodology, definitions) + Redfin metro-county crosswalk."""
    pdir = RAW / "redfin" / "pages"
    for pg in RF_PAGES:
        f.get(f"{RF_NEWS}/{pg}/", pdir / (pg.replace("/", "__") + ".html"))
    add_source(source="Redfin", series_id="data center pages", description="Data Center pages: downloads (JS with S3 "
               "paths), methodology, buyers-sellers, metric definitions", url_or_endpoint=f"{RF_NEWS}/data-center/",
               raw_file="data/raw/redfin/pages/", notes="evidence/methodology only")
    st, _ = f.get(RF_METRO_XWALK, RAW / "redfin" / "metro_county_mapping_all.csv")
    add_source(source="Redfin", series_id="metro_county_mapping_all.csv", description="Redfin metro-county crosswalk",
               url_or_endpoint=RF_METRO_XWALK, raw_file="data/raw/redfin/metro_county_mapping_all.csv")
    if st != 200:
        gap(f"Redfin metro-county crosswalk ({RF_METRO_XWALK}): HTTP {st}")


def pull_redfin(f: Fetcher, socal_cities: set[str]):
    print("== Redfin data center")
    rdir = RAW / "redfin" / "data_center"
    pdir = RAW / "redfin" / "pages"
    # page sources (discovery evidence) + index.json
    pull_redfin_pages(f)
    st, idx = f.get(f"{RF_S3}/index.json", rdir / "index.json")
    if st != 200:
        gap("Redfin data center index.json not reachable")
    # legacy bucket check (documented as gap)
    st_legacy, _ = f.get("https://redfin-public-data.s3.us-west-2.amazonaws.com/redfin_market_tracker/"
                         "us_national_market_tracker.tsv000.gz", cache=False)
    if st_legacy != 200:
        gap(f"Legacy Redfin market tracker TSVs (redfin_market_tracker/*.tsv000.gz) return HTTP {st_legacy} "
            f"(AccessDenied). Substitute: new Data Center CSVs under redfin_data_center/ (same bucket), "
            f"found via the JS in https://www.redfin.com/news/data-center/downloads/ and index.json.")

    frames = {"tracker": [], "tracker_cityzip": [], "weekly": [], "buyers_sellers": []}
    for path, prefix, geo_level in RF_FILES:
        url = f"{RF_S3}/{path}"
        dest = rdir / path
        st, p = f.get(url, dest)
        if st != 200:
            gap(f"Redfin {path}: HTTP {st}")
            continue
        if geo_level == "census_region":
            add_source(source="Redfin", series_id=path, description="Balance of Power by census region (raw only, "
                       "not in clean files: geo_level outside conventions)", url_or_endpoint=url, frequency="M",
                       units="count / percent / ratio", sa="SA", geography="4 census regions", raw_file=str(dest.relative_to(ROOT)))
            continue
        default_sa = "SA" if prefix == "rf_bs" else None
        parts = []
        big = dest.stat().st_size > 300e6
        reader = pd.read_csv(p, dtype={"REGION NAME": str, "METRO": str}, chunksize=400_000 if big else None,
                             low_memory=False, na_values=["NA"])
        for ch in (reader if big else [reader]):
            ch = rf_geo_filter(ch, geo_level, socal_cities)
            if len(ch):
                parts.append(ch)
        if not parts:
            gap(f"Redfin {path}: no rows for target geographies")
            continue
        d = pd.concat(parts, ignore_index=True)
        if geo_level == "city":
            # same city name with two Redfin region ids -> disambiguate
            nid = d.groupby("REGION NAME")["REGION ID"].nunique()
            dups = set(nid[nid > 1].index)
            if dups:
                print(f"  city names with >1 Redfin region id: {sorted(dups)}")
                d.loc[d["REGION NAME"].isin(dups), "REGION NAME"] = (
                    d["REGION NAME"] + " [redfin_id=" + d["REGION ID"].astype(str) + "]")
        m = tidy_redfin_frame(d, prefix, geo_level, default_sa)
        if prefix == "rf_bs":
            bucket = "buyers_sellers"
        elif (m["freq"] == "W").all():
            bucket = "weekly"
        elif geo_level in ("city", "zip"):
            bucket = "tracker_cityzip"
        else:
            bucket = "tracker"
        frames[bucket].append(m[OUT_COLS[:-1]])
        fqs = ",".join(sorted(d["FREQUENCY"].astype(str).unique()))
        add_source(source="Redfin", series_id=f"{path}: " + ", ".join(sorted(m["series"].unique()))[:900],
                   description=f"Redfin Data Center {path.split('/')[0]} ({fqs}); level columns only "
                               f"(MOM/YOY/WOW change columns dropped)",
                   url_or_endpoint=url, frequency=fqs,
                   units="see dict_b.md", sa=",".join(sorted(m["sa"].unique())),
                   geography=f"{geo_level}: " + ("; ".join(sorted(m['geo'].unique())) if geo_level not in ('zip', 'city')
                                                 else f"{m['geo'].nunique()} geos in 6 SoCal counties"),
                   coverage_start=m["date"].min().date(), coverage_end=m["date"].max().date(),
                   raw_file=str(dest.relative_to(ROOT)),
                   notes="LAST UPDATED " + ",".join(sorted(d["LAST UPDATED"].astype(str).unique())[:3]))
        print(f"  {path}: {len(d):,} rows kept -> {len(m):,} long rows")
        if geo_level == "metro" and prefix in ("rf", "rf_bs"):
            missing = (RF_METROS if prefix == "rf" else RF_METROS) - set(d["REGION NAME"].unique())
            if missing:
                gap(f"Redfin {path}: target metros not present: {sorted(missing)}")
    for name, fr in frames.items():
        if fr:
            df = write_clean(pd.concat(fr, ignore_index=True), f"redfin_{name}")
            coverage_summary(df)
            if name == "tracker_cityzip":
                have = set(df.loc[df["geo_level"] == "city", "geo"].str.replace(r" \[.*\]$", "", regex=True))
                miss = [c for c in PRIORITY_CITIES if f"{c}, CA" not in have]
                if miss:
                    gap(f"Redfin city tracker: priority places not present as Redfin cities: {miss}")
                hz = set(df.loc[df["geo_level"] == "zip", "geo"])
                mz = [z for z in PRIORITY_ZIPS if z not in hz]
                if mz:
                    gap(f"Redfin zip tracker: priority ZIPs missing: {mz}")


# ----------------------------------------------------------------------------------------------
# 3. Redfin articles: sellers vs buyers gap
# ----------------------------------------------------------------------------------------------
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
ART_SEARCHES = ["sellers than buyers", "buyers vs sellers", "balance of power", "sellers outnumber buyers"]
ART_LINK_RE = re.compile(r"buyers?-vs-sellers|sellers?-vs-buyers|buyers-market|sellers-market|"
                         r"more-(condo-)?sellers|sellers-than-buyers")
ART_TITLE_RE = re.compile(r"(?i)sellers? than buyers|outnumber|buyers? vs\.? sellers|balance of power|"
                          r"buyer.s market|seller.s market")
SOCAL_ART_METROS = ["Los Angeles", "Anaheim", "San Diego", "Riverside", "Oxnard"]


def wp_text(content_html: str) -> str:
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", content_html)
    t = re.sub(r"(?i)</(p|h\d|li|tr|div|table|figcaption)>|<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)</t[dh]>", " | ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = htmlmod.unescape(t).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t)
    return t.strip()


def ref_month_of_article(slug: str, pub: dt.date) -> dt.date:
    """Reference (data) month of a monthly report: month named in slug if year/month <= pub, else pub-1."""
    m = re.search(r"(" + "|".join(MONTHS) + r")-(\d{4})", slug)
    prev = (pd.Timestamp(pub).to_period("M") - 1).to_timestamp().date()
    if m:
        mo = MONTHS.index(m.group(1)) + 1
        cand = dt.date(int(m.group(2)), mo, 1)
        # slug typos exist (e.g. 'buyers-vs-sellers-january-2025' published Feb 2026): trust month name,
        # take the year that puts it within 3 months before publication
        for y in (pub.year, pub.year - 1):
            c = dt.date(y, mo, 1)
            if 0 <= (pub.year - c.year) * 12 + pub.month - c.month <= 3:
                return c
        return cand
    return prev


def shift_month(d: dt.date, k: int) -> dt.date:
    return (pd.Timestamp(d).to_period("M") + k).to_timestamp().date()


def month_in_sentence(s: str, ref: dt.date) -> dt.date | None:
    """If the sentence says 'in <Month>' (optionally with year), resolve to the latest such month <= ref+0."""
    m = re.search(r"\b(?:in|for|of|during|since|than in)\s+(" + "|".join(m.capitalize() for m in MONTHS) +
                  r")(?:\s+(\d{4}))?\b", s)
    if not m:
        return None
    mo = MONTHS.index(m.group(1).lower()) + 1
    if m.group(2):
        return dt.date(int(m.group(2)), mo, 1)
    y = ref.year if mo <= ref.month else ref.year - 1
    return dt.date(y, mo, 1)


# reference month stated in the article text where it differs from "month before publication"
REF_MONTH_OVERRIDE = {"more-condo-sellers-than-buyers": "2025-08"}  # table titled "... August 2025"
TABLE_GEO_RE = r"^(Anaheim|Los Angeles|Riverside|San Diego|Oxnard)|(?i:^national|^united states)"


def split_sentences(line: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z\u201c\"])", line) if x]


PCT = r"(-?\d{1,3}(?:\.\d+)?)%"
PPT = r"(\d{1,3}(?:\.\d+)?) percentage points"
US = "United States"
GAP = "seller_buyer_pct_difference"
# (slug, fragment that locates the sentence, nth number in sentence, period, geography, metric, units, number regex)
CURATED_QUOTES = [
    ("sellers-vs-buyers-price-impact", "there are 33.7% more sellers than buyers", 0, "2025-04", US, GAP, "percent", PCT),
    ("sellers-vs-buyers-price-impact", "A year ago, sellers outnumbered buyers by just", 0, "2024-04", US, GAP, "percent", PCT),
    ("sellers-vs-buyers-price-impact", "One month later, sellers outnumbered buyers by", 0, "2018-12", US, GAP, "percent", PCT),
    ("sellers-vs-buyers-price-impact", "more condo sellers than buyers", 0, "2025-04", US, GAP + "_condo", "percent", PCT),
    ("sellers-vs-buyers-price-impact", "more single-family-home sellers than single-family-home buyers", 0, "2025-04", US, GAP + "_sfr", "percent", PCT),
    ("sellers-vs-buyers-price-impact", "more single-family-home sellers than single-family-home buyers", 1, "2025-04", US, GAP + "_townhouse", "percent", PCT),
    ("buyers-vs-sellers-july-2025", "more sellers in the market than buyers (or 518,801", 0, "2025-07", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-august-2025", "more home sellers than buyers in the U.S. housing market in August", 0, "2025-08", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-august-2025", "June 2025 is the only month in records", 0, "2025-06", US, GAP, "percent", PCT),
    ("more-condo-sellers-than-buyers", "more condo sellers than buyers (108,945 more) nationwide in August", 0, "2025-08", US, GAP + "_condo", "percent", PCT),
    ("more-condo-sellers-than-buyers", "is down from a peak of", 1, "2025-04", US, GAP + "_condo", "percent", PCT),
    ("more-condo-sellers-than-buyers", "more home sellers than buyers overall in August", 0, "2025-08", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-september-2025", "America had an estimated", 0, "2025-09", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-september-2025", "and it was only marginally greater", 0, "2025-06", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-october-2025", "more home sellers than buyers in the U.S. housing market in October", 0, "2025-10", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2025", "more home sellers than buyers in the U.S. housing market in November", 0, "2025-11", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2025", "a month earlier and 17% a year earlier", 0, "2025-10", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2025", "a month earlier and 17% a year earlier", 1, "2024-11", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-december-2025", "more home sellers than buyers in the U.S. housing market in December", 0, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-december-2025", "percentage points from a month earlier", 0, "2025-12", US, GAP + "_mom_change", "ppts", PPT),
    ("buyers-vs-sellers-december-2025", "percentage points from a month earlier", 1, "2025-12", US, GAP + "_yoy_change", "ppts", PPT),
    ("buyers-vs-sellers-january-2025", "more home sellers than buyers in the U.S. housing market in January", 0, "2026-01", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-january-2025", "more a year earlier", 0, "2025-01", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-january-2025", "The largest gap was in December 2025", 0, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-february-2026", "more home sellers than buyers in the U.S. housing market in February", 0, "2026-02", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-february-2026", "is up from 29.8%", 0, "2025-02", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-march-2026", "more home sellers than buyers in the U.S. housing market in March", 0, "2026-03", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-march-2026", "(or 432,532) a year earlier", 0, "2025-03", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-march-2026", "The largest gap on record is", 0, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-april-2026", "more home sellers than buyers in the U.S. housing market in April", 0, "2026-04", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-april-2026", "more home sellers than buyers in the U.S. housing market in April", 1, "2026-03", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-april-2026", "more home sellers than buyers in the U.S. housing market in April", 2, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-may-2026", "more home sellers than buyers in the U.S. housing market in May", 0, "2026-05", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-may-2026", "more home sellers than buyers in the U.S. housing market in May", 1, "2026-04", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-may-2026", "more home sellers than buyers in the U.S. housing market in May", 2, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "more home sellers than buyers in the U.S. housing market in June", 0, "2026-06", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "down just slightly from", 0, "2026-05", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "down just slightly from", 1, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "Anaheim, CA had 25% more home sellers than buyers in June", 0, "2026-06", "Anaheim, CA (Redfin metro)", GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "Anaheim, CA had 25% more home sellers than buyers in June", 1, "2026-05", "Anaheim, CA (Redfin metro)", GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "Next comes neighboring Riverside, CA", 0, "2026-06", "Riverside, CA (Redfin metro)", GAP, "percent", PCT),
    ("buyers-vs-sellers-june-2026", "Next comes neighboring Riverside, CA", 1, "2026-05", "Riverside, CA (Redfin metro)", GAP, "percent", PCT),
    ("buyers-vs-sellers-july-2026", "more home sellers than buyers in the U.S. housing market in July", 0, "2026-07", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-july-2026", "more home sellers than buyers in the U.S. housing market in July", 1, "2025-12", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-july-2026", "more home sellers than buyers in the U.S. housing market in July", 2, "2026-06", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-august-2026", "more home sellers than buyers in the U.S. in August", 0, "2026-08", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-august-2026", "more home sellers than buyers in the U.S. in August", 1, "2026-07", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-september-2026", "more home sellers than buyers in the U.S. housing market in September", 0, "2026-09", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-september-2026", "the margin is up sharply from", 0, "2026-08", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-october-2026", "more home sellers than buyers in the U.S. housing market in October", 0, "2026-10", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-october-2026", "and the margin is up from", 0, "2026-09", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2026", "more home sellers than buyers in November, the biggest gap", 0, "2026-11", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2026", "The margin is up from", 0, "2026-10", US, GAP, "percent", PCT),
    ("buyers-vs-sellers-november-2026", "The margin is up from", 1, "2025-11", US, GAP, "percent", PCT),
]


def pull_articles(f: Fetcher):
    print("== Redfin articles")
    adir = RAW / "redfin" / "articles"
    adir.mkdir(parents=True, exist_ok=True)
    found: dict[str, dict] = {}
    for q in ART_SEARCHES:
        for page in range(1, 20):
            st, body = f.get(f"{RF_NEWS}/wp-json/wp/v2/posts",
                             params={"search": q, "per_page": 100, "page": page, "_fields": "id,date,link,slug,title"},
                             cache=False)
            if st != 200 or not body:
                break
            items = json.loads(body)
            if not items:
                break
            for it in items:
                title = htmlmod.unescape(it["title"]["rendered"])
                if ART_LINK_RE.search(it["slug"]) or ART_TITLE_RE.search(title):
                    found[it["slug"]] = {"slug": it["slug"], "link": it["link"], "date": it["date"], "title": title}
            if len(items) < 100:
                break
    # slug probes for the monthly report series
    for y in (2024, 2025, 2026):
        for mo in MONTHS:
            slug = f"buyers-vs-sellers-{mo}-{y}"
            if slug in found:
                continue
            st, body = f.get(f"{RF_NEWS}/wp-json/wp/v2/posts", params={"slug": slug, "_fields": "id,date,link,slug,title"},
                             cache=False)
            if st == 200 and body:
                items = json.loads(body)
                for it in items:
                    found[it["slug"]] = {"slug": it["slug"], "link": it["link"], "date": it["date"],
                                         "title": htmlmod.unescape(it["title"]["rendered"])}
    # keep 2023+ (the Balance of Power series of reports starts 2025; earlier hits are unrelated)
    arts = sorted((a for a in found.values() if a["date"] >= "2023-01-01"), key=lambda a: a["date"])
    print(f"  {len(arts)} candidate articles")
    pd.DataFrame(arts).to_csv(RAW / "redfin" / "articles_index.csv", index=False)

    sent_rows, quote_rows = [], []
    texts, posts = {}, {}
    retrieved = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    for a in arts:
        slug = a["slug"]
        f.get(a["link"], adir / f"{slug}.html")
        st, jp = f.get(f"{RF_NEWS}/wp-json/wp/v2/posts", adir / f"{slug}.json",
                       params={"slug": slug, "_fields": "id,date,modified,link,slug,title,content"})
        if st != 200:
            gap(f"Redfin article {a['link']}: HTTP {st}")
            continue
        post = json.loads(Path(jp).read_text())[0]
        chtml = post["content"]["rendered"]
        text = wp_text(chtml)
        (adir / f"{slug}.txt").write_text(text)
        texts[slug], posts[slug] = text, post
        pub = dt.date.fromisoformat(post["date"][:10])
        ref = ref_month_of_article(slug, pub)
        if slug in REF_MONTH_OVERRIDE:
            ref = dt.date.fromisoformat(REF_MONTH_OVERRIDE[slug] + "-01")
        a["ref_month"] = ref.strftime("%Y-%m")
        a["modified"] = post.get("modified", "")
        url = post["link"]
        a["datawrapper_ids"] = sorted(set(re.findall(r"datawrapper\.dwcdn\.net/([A-Za-z0-9]{5})", chtml)))
        # audit file: every sentence mentioning sellers/buyers with a percent
        for line in text.split("\n"):
            for snt in split_sentences(line):
                if "%" in snt and re.search(r"(?i)seller|buyer|margin|gap", snt):
                    sent_rows.append({"slug": slug, "url": url, "pub_date": pub, "ref_month": ref, "text": snt})
            if re.search(r"(?i)we estimated the number of buyers|estimated number of sellers", line):
                sent_rows.append({"slug": slug, "url": url, "pub_date": pub, "ref_month": ref,
                                  "text": "[methodology] " + line})
        # metro tables in the Balance-of-Power reports -> SoCal + national rows
        if "<table" in chtml and re.search(r"buyers?-vs-sellers|sellers-vs-buyers|condo-sellers", slug):
            try:
                tables = pd.read_html(io.StringIO(chtml))
            except ValueError:
                tables = []
            for ti, t in enumerate(tables):
                t.to_csv(adir / f"{slug}__table{ti}.csv", index=False)
                hdr = " | ".join(str(c) for c in t.columns)
                for _, row in t.iterrows():
                    cells = [str(c).strip() for c in row.tolist() if str(c).strip() not in ("", "nan")]
                    name = next((c for c in cells if re.search(TABLE_GEO_RE, c)), None)
                    if not name:
                        continue
                    pcts = [c for c in cells if re.fullmatch(r"-?\d{1,3}(?:\.\d+)?%", c)]
                    if not pcts:
                        continue
                    is_nat = bool(re.search(r"(?i)national|united states", name))
                    geo = "United States" if is_nat else f"{name} (Redfin metro)"
                    metric = "seller_buyer_pct_difference" + ("_condo" if "condo" in slug else "")
                    quote_rows.append(dict(source="Redfin", url=url, retrieved_utc=retrieved, geography=geo,
                                           period=ref.strftime("%Y-%m"), metric=metric + " [article table]",
                                           value=float(pcts[0].rstrip("%")), units="percent",
                                           verbatim_quote=f"[table {ti}; header: {hdr}] " + " | ".join(cells)))
    # curated statements: fragment located in the downloaded text; value parsed from that sentence
    for slug, frag, nth, period, geo, metric, units, num_re in CURATED_QUOTES:
        if slug not in texts:
            gap(f"curated quote source missing: {slug}")
            continue
        sent = next((snt for line in texts[slug].split("\n") for snt in split_sentences(line) if frag in snt), None)
        if sent is None:
            print(f"  WARNING: fragment not found in {slug}: {frag!r}")
            gap(f"Quote fragment not found in {slug}: {frag!r}")
            continue
        nums = re.findall(num_re, sent)
        quote_rows.append(dict(source="Redfin", url=posts[slug]["link"], retrieved_utc=retrieved, geography=geo,
                               period=period, metric=metric, value=float(nums[nth]), units=units,
                               verbatim_quote=sent))
    pd.DataFrame(sent_rows).to_csv(RAW / "redfin" / "article_sentences.csv", index=False)
    q = pd.DataFrame(quote_rows)
    if len(q):
        add_source(source="Redfin", series_id="quoted seller_buyer_pct_difference (articles)",
                   description=f"Published 'X% more sellers than buyers' figures quoted verbatim from {len(arts)} Redfin "
                               f"news articles (WordPress REST API); national + SoCal metro table rows",
                   url_or_endpoint=f"{RF_NEWS}/wp-json/wp/v2/posts?slug=<slug>", frequency="M (irregular vintages)",
                   units="percent", sa="SA (per Redfin)", geography="United States; Anaheim, Los Angeles, Riverside, San Diego (Redfin metros)",
                   coverage_start=min(q["period"]), coverage_end=max(q["period"]),
                   raw_file="data/raw/redfin/quoted_figures.csv; data/raw/redfin/articles/",
                   notes="values differ across article vintages (revisions); see articles_index.csv for publish dates")
    pd.DataFrame(arts).to_csv(RAW / "redfin" / "articles_index.csv", index=False)
    print(f"  {len(sent_rows)} audit sentences, {len(q)} quoted figures")

    # one attempt at a datawrapper CSV (host is expected to be blocked by the sandbox proxy)
    dws = [(a["slug"], i) for a in arts for i in a.get("datawrapper_ids", [])]
    if dws:
        slug, cid = dws[-1]
        st, _ = f.get(f"https://datawrapper.dwcdn.net/{cid}/dataset.csv", RAW / "redfin" / "datawrapper" / f"{cid}.csv", retries=1)
        if st != 200:
            gap(f"Datawrapper chart CSVs (e.g. https://datawrapper.dwcdn.net/{cid}/dataset.csv from {slug}): "
                f"not reachable (status {st}). Substitute: Redfin Data Center buyers_and_sellers CSVs, which "
                f"contain the full monthly series.")
    return q


def finalize_quotes(q: pd.DataFrame):
    """Write quoted_figures.csv in the conventions schema (rows de-duplicated)."""
    cols = ["source", "url", "retrieved_utc", "geography", "period", "metric", "value", "units", "verbatim_quote"]
    q = q.copy()
    q = q.drop_duplicates(["url", "geography", "period", "metric", "value", "verbatim_quote"])
    q = q.sort_values(["geography", "metric", "period", "url"])
    p = RAW / "redfin" / "quoted_figures.csv"
    q[cols].to_csv(p, index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"  wrote {p.relative_to(ROOT)}: {len(q)} rows")
    return q


# ----------------------------------------------------------------------------------------------
# 4. Zillow
# ----------------------------------------------------------------------------------------------
ZHVI_VARIANTS = [
    # (file stem after Geo_, series, sa, description)
    ("zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month", "zillow_zhvi_all_mid_sm_sa", "SA",
     "ZHVI all homes (SFR+condo), mid tier (33-67th pct), smoothed, seasonally adjusted"),
    ("zhvi_uc_sfrcondo_tier_0.33_0.67_month", "zillow_zhvi_all_mid_raw", "NSA",
     "ZHVI all homes, mid tier, raw (not smoothed, not SA)"),
    ("zhvi_uc_sfrcondo_tier_0.0_0.33_sm_sa_month", "zillow_zhvi_all_bottom_sm_sa", "SA",
     "ZHVI all homes, bottom tier (5-35th pct), smoothed, SA"),
    ("zhvi_uc_sfrcondo_tier_0.67_1.0_sm_sa_month", "zillow_zhvi_all_top_sm_sa", "SA",
     "ZHVI all homes, top tier (65-95th pct), smoothed, SA"),
    ("zhvi_uc_sfr_sm_sa_month", "zillow_zhvi_sfr_sm_sa", "SA", "ZHVI single-family homes, smoothed, SA"),
    ("zhvi_uc_condo_sm_sa_month", "zillow_zhvi_condo_sm_sa", "SA", "ZHVI condo/co-op, smoothed, SA"),
]
ZHVI_GEOS = ["State", "Metro", "County", "City", "Zip"]
ZW_METRO_FILES = [
    # (dir, stem, series, units, sa, description)
    ("invt_fs", "invt_fs_uc_sfrcondo_sm_month", "zillow_for_sale_inventory_sm", "count", "NSA", "For-sale inventory, smoothed (3-mo)"),
    ("invt_fs", "invt_fs_uc_sfrcondo_month", "zillow_for_sale_inventory_raw", "count", "NSA", "For-sale inventory, raw"),
    ("new_listings", "new_listings_uc_sfrcondo_sm_month", "zillow_new_listings_sm", "count", "NSA", "New listings, smoothed"),
    ("new_listings", "new_listings_uc_sfrcondo_month", "zillow_new_listings_raw", "count", "NSA", "New listings, raw"),
    ("new_pending", "new_pending_uc_sfrcondo_sm_month", "zillow_newly_pending_sm", "count", "NSA", "Newly pending listings, smoothed"),
    ("new_pending", "new_pending_uc_sfrcondo_month", "zillow_newly_pending_raw", "count", "NSA", "Newly pending listings, raw"),
    ("sales_count_now", "sales_count_now_uc_sfrcondo_month", "zillow_sales_count_nowcast", "count", "NSA", "Sales count nowcast"),
    ("med_doz_pending", "med_doz_pending_uc_sfrcondo_sm_month", "zillow_median_days_to_pending_sm", "days", "NSA", "Median days to pending, smoothed"),
    ("med_doz_pending", "med_doz_pending_uc_sfrcondo_month", "zillow_median_days_to_pending_raw", "days", "NSA", "Median days to pending, raw"),
    ("mean_doz_pending", "mean_doz_pending_uc_sfrcondo_sm_month", "zillow_mean_days_to_pending_sm", "days", "NSA", "Mean days to pending, smoothed"),
    ("perc_listings_price_cut", "perc_listings_price_cut_uc_sfrcondo_sm_month", "zillow_share_listings_price_cut_sm", "share (0-1)", "NSA", "Share of listings with a price cut, smoothed"),
    ("perc_listings_price_cut", "perc_listings_price_cut_uc_sfrcondo_month", "zillow_share_listings_price_cut_raw", "share (0-1)", "NSA", "Share of listings with a price cut, raw"),
    ("mean_sale_to_list", "mean_sale_to_list_uc_sfrcondo_sm_month", "zillow_mean_sale_to_list_sm", "ratio", "NSA", "Mean sale-to-list ratio, smoothed"),
    ("mean_sale_to_list", "mean_sale_to_list_uc_sfrcondo_month", "zillow_mean_sale_to_list_raw", "ratio", "NSA", "Mean sale-to-list ratio, raw"),
    ("pct_sold_above_list", "pct_sold_above_list_uc_sfrcondo_sm_month", "zillow_share_sold_above_list_sm", "share (0-1)", "NSA", "Share sold above list, smoothed"),
    ("pct_sold_above_list", "pct_sold_above_list_uc_sfrcondo_month", "zillow_share_sold_above_list_raw", "share (0-1)", "NSA", "Share sold above list, raw"),
    ("median_sale_price", "median_sale_price_uc_sfrcondo_sm_sa_month", "zillow_median_sale_price_sm_sa", "USD", "SA", "Median sale price, smoothed, SA"),
    ("median_sale_price", "median_sale_price_uc_sfrcondo_month", "zillow_median_sale_price_raw", "USD", "NSA", "Median sale price, raw"),
    ("mlp", "mlp_uc_sfrcondo_sm_month", "zillow_median_list_price_sm", "USD", "NSA", "Median list price, smoothed"),
    ("market_temp_index", "market_temp_index_uc_sfrcondo_month", "zillow_market_heat_index", "index", "NSA", "Market heat index"),
    ("new_con_sales_count_raw", "new_con_sales_count_raw_uc_sfrcondo_month", "zillow_newcon_sales_count_raw", "count", "NSA", "New construction sales count, raw"),
    ("new_con_median_sale_price", "new_con_median_sale_price_uc_sfrcondo_month", "zillow_newcon_median_sale_price", "USD", "NSA", "New construction median sale price"),
    ("new_con_mean_sale_price", "new_con_mean_sale_price_uc_sfrcondo_month", "zillow_newcon_mean_sale_price", "USD", "NSA", "New construction mean sale price"),
    ("zori", "zori_uc_sfrcondomfr_sm_month", "zillow_zori_sm", "USD/month", "NSA", "ZORI all homes+multifamily, smoothed"),
    ("zori", "zori_uc_sfrcondomfr_sm_sa_month", "zillow_zori_sm_sa", "USD/month", "SA", "ZORI, smoothed, SA"),
]
ZORI_EXTRA_GEOS = ["County", "Zip", "City"]


def zw_filter(d: pd.DataFrame, geo: str, xz: pd.DataFrame, xc: pd.DataFrame) -> pd.DataFrame:
    if geo == "Metro":
        return d[(d["RegionType"] == "country") | d["RegionName"].isin(ZW_METROS)]
    if geo == "State":
        return d[d["RegionName"] == "California"]
    if geo == "County":
        return d[(d["State"] == "CA") & d["RegionName"].isin(SOCAL_COUNTY_SHORT)]
    if geo == "Zip":
        return d[d["RegionName"].astype(str).str.zfill(5).isin(set(xz["zip"]))]
    if geo == "City":
        return d[(d["State"] == "CA") & d["CountyName"].isin(SOCAL_COUNTY_SHORT)]
    return d.iloc[0:0]


def zw_long(d: pd.DataFrame, geo: str, series: str, units: str, sa: str) -> pd.DataFrame:
    datecols = [c for c in d.columns if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(c))]
    idc = [c for c in d.columns if c not in datecols]
    d = d.copy()
    if geo == "Metro":
        d["geo"] = d["RegionName"]
        d["geo_level"] = d["RegionType"].map({"country": "nation", "msa": "metro"}).fillna("metro")
    elif geo == "State":
        d["geo"], d["geo_level"] = "California", "state"
    elif geo == "County":
        d["geo"], d["geo_level"] = d["RegionName"] + ", CA", "county"
    elif geo == "Zip":
        d["geo"], d["geo_level"] = d["RegionName"].astype(str).str.zfill(5), "zip"
    elif geo == "City":
        # disambiguate duplicate city names across counties
        d["geo"] = d["RegionName"] + ", CA"
        dup = d["geo"].duplicated(keep=False)
        d.loc[dup, "geo"] = d["RegionName"] + ", CA [" + d["CountyName"] + "]"
        d["geo_level"] = "city"
    m = d.melt(id_vars=["geo", "geo_level"], value_vars=datecols, var_name="d", value_name="value")
    m["date"] = month_start(m["d"])
    m["freq"], m["source"], m["series"], m["units"], m["sa"] = "M", "Zillow", series, units, sa
    return m.dropna(subset=["value"])


def pull_zillow(f: Fetcher, xz: pd.DataFrame, xc: pd.DataFrame):
    print("== Zillow")
    zdir = RAW / "zillow"
    out, out_zip = [], []
    jobs = []
    for stem, series, sa, desc in ZHVI_VARIANTS:
        for geo in ZHVI_GEOS:
            jobs.append(("zhvi", f"{geo}_{stem}", series, "USD", sa, desc, geo))
    for dname, stem, series, units, sa, desc in ZW_METRO_FILES:
        jobs.append((dname, f"Metro_{stem}", series, units, sa, desc, "Metro"))
        if dname == "zori" and stem.endswith("_sm_month"):
            for geo in ZORI_EXTRA_GEOS:
                jobs.append((dname, f"{geo}_{stem}", series, units, sa, desc, geo))
    for dname, fn, series, units, sa, desc, geo in jobs:
        url = f"{ZW_BASE}/{dname}/{fn}.csv"
        dest = zdir / dname / f"{fn}.csv"
        st, p = f.get(url, dest)
        if st != 200:
            gap(f"Zillow {dname}/{fn}.csv: HTTP {st} (file not published at this geography/name)")
            continue
        d = pd.read_csv(p, dtype={"RegionName": str}, low_memory=False)
        d = zw_filter(d, geo, xz, xc)
        if d.empty:
            gap(f"Zillow {fn}: no rows for target geographies")
            continue
        m = zw_long(d, geo, series, units, sa)
        (out_zip if geo == "Zip" else out).append(m[OUT_COLS[:-1]])
        add_source(source="Zillow", series_id=f"{series} [{fn}]", description=desc, url_or_endpoint=url,
                   frequency="M", units=units, sa=sa,
                   geography=f"{geo}: " + ("; ".join(sorted(m['geo'].unique())) if geo in ("Metro", "State", "County")
                                           else f"{m['geo'].nunique()} geos in 6 SoCal counties"),
                   coverage_start=m["date"].min().date(), coverage_end=m["date"].max().date(),
                   raw_file=str(dest.relative_to(ROOT)),
                   notes="month-end dates in source converted to month-start")
        print(f"  {fn}: {d.shape[0]} regions -> {len(m):,} rows")
    if out:
        df = write_clean(pd.concat(out, ignore_index=True), "zillow")
        coverage_summary(df)
    if out_zip:
        df = write_clean(pd.concat(out_zip, ignore_index=True), "zillow_zip")
        coverage_summary(df)


# ----------------------------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--steps", default="zillow,redfin,realtor,pages,articles")
    a = ap.parse_args()
    steps = set(a.steps.split(","))
    f = Fetcher(a.refresh)
    print(f"vintage {VINTAGE}; root {ROOT}")
    xz, xc = zillow_xwalk(f)
    xwalk = xz[["zip", "City", "CountyName", "Metro"]].rename(columns={"City": "zillow_city", "CountyName": "county",
                                                                       "Metro": "zillow_metro"})
    CLEAN.mkdir(parents=True, exist_ok=True)
    xwalk.sort_values("zip").to_csv(CLEAN / "b_zip_county_xwalk.csv", index=False)
    socal_cities = set(xc["RegionName"] + ", CA")
    print(f"crosswalk: {len(xz)} SoCal ZIPs, {len(socal_cities)} SoCal cities (Zillow)")

    if "zillow" in steps:
        pull_zillow(f, xz, xc)
    if "redfin" in steps:
        pull_redfin(f, socal_cities)
    if "realtor" in steps:
        socal_zips = set(xz["zip"])
        rz = CLEAN / "b_redfin_tracker_cityzip.parquet"
        if rz.exists():
            r = pd.read_parquet(rz, columns=["geo_level", "geo"])
            socal_zips |= set(r.loc[r["geo_level"] == "zip", "geo"].unique())
        pull_realtor(f, socal_zips)
    if "docs" in steps:
        parts = [pd.read_csv(p, dtype=str) for p in sorted(LOGDIR.glob("b_sources_*.csv")) if p.stat().st_size > 1]
        if parts:
            sl = pd.concat(parts, ignore_index=True).drop_duplicates(["source", "series_id", "url_or_endpoint"], keep="last")
            sl.to_csv(DATA / "sources_log_b.csv", index=False)
            print(f"  wrote data/sources_log_b.csv: {len(sl)} rows")
        return
    if "pages" in steps:
        pull_redfin_pages(f)
    if "articles" in steps:
        q = pull_articles(f)
        if q is not None and len(q):
            finalize_quotes(q)

    # sources log & gaps for this run are appended per step (files rebuilt by write_docs)
    tag = "_".join(sorted(steps))
    LOGDIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(SOURCES_LOG).to_csv(LOGDIR / f"b_sources_{tag}.csv", index=False)
    (LOGDIR / f"b_gaps_{tag}.txt").write_text("\n".join(GAPS) + "\n")
    print("done.")


if __name__ == "__main__":
    main()
