"""Pull CRMLS (Trestle-sourced) listing records via the agency's own IDX gateway.

Route: https://xolde.com/homes/api/idx-gw/api/idx/search  (agency site -> Hermes idx-gateway -> trestle_listings mirror)
The gateway serves the agency's licensed CRMLS IDX Plus feed, mirrored on Hermes. This script:
  * pages through Active, Pending and Closed records (200/page, cursor pagination, ~1 req/s)
  * keeps ONLY non-identifying analytic fields (no agent, brokerage, street address, or coordinates)
  * caches each page to data/raw/crmls_gateway/<status>/page_XXXXX.json (gitignored) and is resumable
  * writes data/clean/d_crmls_listings.parquet (listing-level, NOT for publication; aggregate only)
Usage: python3 -I code/01d_pull_crmls_gateway.py [--status Active,Pending,Closed]
"""
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "crmls_gateway"
CLEAN = ROOT / "data" / "clean"
LOG = ROOT / "data" / "raw" / "_logs" / "d_crmls_gateway.log"
URL = "https://xolde.com/homes/api/idx-gw/api/idx/search"
KEEP = ["id", "status", "propertyType", "priceCents", "previousListPriceCents", "priceCutCents", "priceCutDate",
        "closePriceCents", "closeDate", "onMarketDate", "daysOnMarket", "bedroomsCount", "bathroomsCount",
        "unitsCount", "sqftTotal", "sqftLot", "isAssumable", "associationFee"]
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (housing-research)"


def log(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{pd.Timestamp.now("UTC").isoformat()} {msg}\n")


def get(params):
    for attempt in range(6):
        try:
            r = S.get(URL, params=params, timeout=120)
            log(f"GET status={params.get('status')} cursor={'y' if params.get('cursor') else 'n'} -> {r.status_code} {len(r.content)}")
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504, 520, 522, 524):
                time.sleep(5 * 2 ** attempt)
                continue
            r.raise_for_status()
        except requests.RequestException as e:
            log(f"ERR {e}")
            time.sleep(5 * 2 ** attempt)
    raise RuntimeError("gateway unavailable after retries")


def slim(rec):
    out = {k: rec.get(k) for k in KEEP}
    a = rec.get("address") or {}
    out["city"] = a.get("city")
    out["postalCode"] = (a.get("postalCode") or "")[:5]
    out["state"] = a.get("stateOrProvince")
    return out


def socal_zips():
    x = pd.read_csv(CLEAN / "b_zip_county_xwalk.csv", dtype=str)
    zips = set(x["zip"].str[:5])
    try:
        r = pd.read_parquet(CLEAN / "b_realtor.parquet", columns=["geo_level", "geo"])
        zips |= set(r.loc[r.geo_level == "zip", "geo"].astype(str).str[:5])
    except Exception as e:  # noqa
        log(f"realtor zip list unavailable: {e}")
    return sorted(z for z in zips if z.isdigit())


def pull_zip(status, z):
    d = RAW / status
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"zip_{z}.json"
    if out.exists():
        return 0
    rows, cur, total = [], None, None
    while True:
        p = {"status": status, "postal_code": z, "limit": 200, "sort": "newest"}
        if cur:
            p["cursor"] = cur
        js = get(p)
        total = js.get("total")
        rows += [slim(x) for x in js.get("listings", [])]
        cur = js.get("next_cursor")
        if not js.get("has_more") or not cur:
            break
        time.sleep(0.3)
    out.write_text(json.dumps({"total": total, "rows": rows}))
    return len(rows)


def pull(status, workers=3):
    from concurrent.futures import ThreadPoolExecutor
    zips = socal_zips()
    n = 0
    with ThreadPoolExecutor(workers) as ex:
        for i, k in enumerate(ex.map(lambda z: pull_zip(status, z), zips)):
            n += k
            if i % 100 == 0:
                print(status, i, "/", len(zips), "zips", n, "rows", flush=True)
    print(status, "complete", len(zips), "zips", flush=True)


def build():
    frames = []
    for d in sorted(RAW.iterdir()):
        if not d.is_dir():
            continue
        for f in sorted(d.glob("zip_*.json")):
            frames.append(pd.DataFrame(json.loads(f.read_text())["rows"]))
    df = pd.concat(frames, ignore_index=True).drop_duplicates(["id", "status"], keep="first")
    for c in ["priceCents", "previousListPriceCents", "priceCutCents", "closePriceCents"]:
        df[c.replace("Cents", "")] = pd.to_numeric(df[c], errors="coerce") / 100
        df = df.drop(columns=c)
    for c in ["closeDate", "onMarketDate", "priceCutDate"]:
        df[c] = pd.to_datetime(df[c], errors="coerce", utc=True).dt.tz_localize(None).dt.normalize()
    df["pull_date"] = pd.Timestamp.now("UTC").normalize().tz_localize(None)
    CLEAN.mkdir(parents=True, exist_ok=True)
    df.to_parquet(CLEAN / "d_crmls_listings.parquet", index=False)
    print("rows", len(df), df["status"].value_counts().to_dict())


if __name__ == "__main__":
    statuses = ["Active", "Pending", "Closed"]
    if "--status" in sys.argv:
        statuses = sys.argv[sys.argv.index("--status") + 1].split(",")
    if "--build-only" not in sys.argv:
        for s in statuses:
            pull(s)
    build()
