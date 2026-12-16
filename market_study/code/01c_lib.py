"""Shared helpers for prefix-c pull scripts (C.A.R., NAR, distress, forecasts).
Follows code/CONVENTIONS.md: requests, UA, timeout=180, 4 retries w/ backoff, ~1s pacing, request log."""
import os, sys, time, datetime as dt, csv, pathlib, requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
LOG = RAW / "_logs" / "c.log"
UA = {"User-Agent": "Mozilla/5.0 (housing-research)"}
REFRESH = "--refresh" in sys.argv
VINTAGE = dt.date.today().isoformat()
_last = [0.0]


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(url, status, nbytes, note=""):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{utcnow()}\t{status}\t{nbytes}\t{url}\t{note}\n")


def get(url, retries=4, **kw):
    """GET with pacing, retries, exponential backoff, logging. Returns Response or None."""
    for i in range(retries):
        wait = 1.0 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get(url, headers=UA, timeout=180, **kw)
            _last[0] = time.time()
            log(url, r.status_code, len(r.content))
            if r.status_code == 200:
                return r
            if r.status_code in (403, 404, 407, 410):
                return r
        except Exception as e:  # noqa
            _last[0] = time.time()
            log(url, "ERR", 0, repr(e)[:200])
        time.sleep(2 ** i)
    return None


def fetch(url, dest, refresh=None):
    """Download url to dest (byte-for-byte) unless cached. Returns path or None."""
    dest = pathlib.Path(dest)
    refresh = REFRESH if refresh is None else refresh
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest
    r = get(url)
    if r is None or r.status_code != 200:
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    return dest


QF_COLS = ["source", "url", "retrieved_utc", "geography", "period", "metric", "value", "units", "verbatim_quote"]


def write_quoted(source_dir, rows):
    """rows: list of dicts with QF_COLS (retrieved_utc optional)."""
    p = RAW / source_dir / "quoted_figures.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=QF_COLS)
        w.writeheader()
        for r in rows:
            r = dict(r)
            r.setdefault("retrieved_utc", VINTAGE)
            w.writerow({k: r.get(k, "") for k in QF_COLS})
    return p


TIDY_COLS = ["date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa", "vintage"]


def write_tidy(df, name):
    import pandas as pd
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"])
    df["vintage"] = VINTAGE
    df = df[TIDY_COLS].sort_values(["series", "geo", "date"]).reset_index(drop=True)
    CLEAN.mkdir(parents=True, exist_ok=True)
    df.to_parquet(CLEAN / f"{name}.parquet", index=False)
    df.to_csv(CLEAN / f"{name}.csv", index=False)
    return df
