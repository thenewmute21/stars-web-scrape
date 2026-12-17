"""01f_nar_history.py -- NAR national existing-home history 1999-2012 (prefix f).

NAR's historical EHS file is paid (store.realtor) and FRED/ALFRED carry only 13 months, so this
script assembles the history from four retrieved sources (nothing typed from memory):

 1. Trading Economics monthly existing-home sales SAAR (NAR series, symbol UNITEDSTAEXIHOMSAL),
    a CSV snapshot committed to a public GitHub repo (raw.githubusercontent.com, allowlisted).
    Rows for 2005-2012 carry LastUpdate 2013-10-29..2015-04-25, i.e. post-Dec-2011-benchmark vintage.
    Cross-check: July 2010 = 3,450 thousand, matching NAR's own Nov-2026 release text
    ("the lowest since July 2010 (3.45 million)", data/raw/nar/quoted_figures.csv).
 2. Federal Reserve Board Greenbook Part 2 (2006-01 .. 2010-04), table "Private Housing Activity":
    existing SINGLE-FAMILY sales (NAR) and months' supply computed by Board staff from seasonally
    adjusted inventories / SA sales. Supplementary series only (not NAR's total months' supply).
 3. NAR's own Realtors Confidence Index PDF for Sept 2011 (www.nar.realtor), distressed share.
 4. Figures quoted by outlets (Calculated Risk, CNNMoney, HousingWire, RISMedia, CNBC, NMP) that were
    retrieved with the WebSearch tool on 2026-12-17 (those hosts are not on the sandbox allowlist,
    so pages could not be downloaded). Each figure is stored with the outlet URL and the text the
    search tool returned (page title or extract) in data/raw/nar_history/websearch/extracts.csv.
    HUD USHMC PDFs (www.huduser.gov) were the preferred source but the host answers every request
    with an empty HTTP 202 bot challenge (see gaps_f.md).

Outputs: data/raw/nar_history/quoted_figures.csv, data/clean/f_nar_history.{parquet,csv},
         data/sources_log_f.csv.   Run: python3 -I code/01f_nar_history.py [--refresh]
"""
import importlib.util, pathlib, re, subprocess, io, csv
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
lib.LOG = lib.RAW / "_logs" / "f.log"
RAW = lib.RAW / "nar_history"
US = "United States"

TE_URL = ("https://raw.githubusercontent.com/vechenn/inflation-rate-prediction/HEAD/data/external/features/"
          "historical_country_united_states_indicator_existing_home_sales_.csv")
TE_URL2 = ("https://raw.githubusercontent.com/yonghl1018/Project-1/HEAD/Resources/"
           "historical_country_United_States_indicator_Existing_Home_Sales.csv")
FED = "https://www.federalreserve.gov/monetarypolicy/"
RCI_URL = "https://www.nar.realtor/sites/default/files/reports/2011/realtors-confidence-index-2011-09.pdf"
MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
          "aug": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}


def tidy_row(date, freq, source, series, value, units, sa):
    return dict(date=date, freq=freq, geo_level="nation", geo=US, source=source, series=series,
                value=value, units=units, sa=sa)


# ---------------------------------------------------------------- 1. Trading Economics CSV (GitHub)
def trading_economics():
    out = []
    for url, name in [(TE_URL, "te_existing_home_sales_vechenn.csv"), (TE_URL2, "te_existing_home_sales_yonghl1018.csv")]:
        lib.fetch(url, RAW / "github" / name)
    p = RAW / "github" / "te_existing_home_sales_vechenn.csv"
    t = p.read_bytes().decode("utf-8", "ignore").replace("\r\n", "\n").replace("\r", "\n")
    d = pd.read_csv(io.StringIO(t))
    d["DateTime"] = pd.to_datetime(d["DateTime"])
    d = d[(d.DateTime >= "1999-01-01") & (d.DateTime < "2013-01-01")]
    for _, r in d.iterrows():
        out.append(tidy_row(r.DateTime.to_period("M").to_timestamp(), "M",
                            "NAR (via Trading Economics CSV on GitHub)", "nar_sales_saar",
                            float(r["Close"]) * 1000, "units, SAAR", "SA"))
    chk = d[d.DateTime.dt.strftime("%Y-%m") == "2010-07"]["Close"].iloc[0]
    print(f"TE rows 1999-2012: {len(d)}; 2010-07 = {chk} thousand (NAR 2026 release text: 3.45 million)")
    return out, d


# ---------------------------------------------------------------- 2. Greenbook Part 2 tables
def greenbook():
    out, files = [], []
    for y in range(2006, 2011):
        lib.fetch(f"{FED}fomchistorical{y}.htm", RAW / "fed" / f"fomchistorical{y}.htm")
        files += re.findall(r"FOMC\d{8}gbpt2\d{8}\.pdf", (RAW / "fed" / f"fomchistorical{y}.htm").read_text(errors="ignore"))
    for f in sorted(set(files)):
        p = lib.fetch(f"{FED}files/{f}", RAW / "fed" / f)
        if p is None:
            continue
        txt = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
        i = txt.find("Private Housing Activity")
        if i < 0:
            print("no table:", f); continue
        lines = txt[i:i + 6000].splitlines()
        yr_line = next(l for l in lines[1:5] if re.fullmatch(r"\s*(\d{4}\s*)+", l))
        last_year = max(int(x) for x in re.findall(r"\d{4}", yr_line))
        hdr = next(l for l in lines if l.strip().startswith("Sector"))
        cols = hdr.split()[1:]
        j = next(k for k, l in enumerate(lines) if l.strip() == "Existing homes")
        rows = {}
        for l in lines[j + 1:j + 3]:
            name = "sales" if l.strip().startswith("Sales") else "ms"
            vals = re.findall(r"n\.a\.|\d*\.\d+", l)
            rows[name] = vals[-len(cols):]
        # assign years to month columns (walk backwards from the last column)
        mcols = [(k, MONTHS[c.rstrip(".").lower()]) for k, c in enumerate(cols) if c.rstrip(".").lower() in MONTHS]
        y, prev, dates = last_year, None, {}
        for k, m in reversed(mcols):
            if prev is not None and m > prev:
                y -= 1
            dates[k] = pd.Timestamp(y, m, 1); prev = m
        vintage = pd.Timestamp(f[-12:-4][:4] + "-" + f[-12:-4][4:6] + "-" + f[-12:-4][6:])
        for k, dt in dates.items():
            for name, series, units in [("sales", "nar_sf_sales_saar_frb", "units, SAAR"),
                                        ("ms", "nar_sf_months_supply_frbsa", "months")]:
                v = rows[name][k]
                if v == "n.a.":
                    continue
                val = float(v) * 1e6 if name == "sales" else float(v)
                out.append(dict(tidy_row(dt, "M", "NAR (via Federal Reserve Board Greenbook)", series, val, units, "SA"),
                                _vintage=vintage, _file=f))
    g = pd.DataFrame(out).sort_values("_vintage").drop_duplicates(["series", "date"], keep="last")
    print(f"Greenbook: {len(set(files))} files, {len(g)} latest-vintage points")
    return g.drop(columns=["_vintage", "_file"]).to_dict("records")


# ---------------------------------------------------------------- 3. NAR RCI PDF (primary)
def rci():
    p = lib.fetch(RCI_URL, RAW / "rci" / "rci_2011-09.pdf")
    # the paragraph is interleaved with chart labels in -layout mode, so read the plain text flow
    plain = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True).stdout
    plain = re.sub(r"\s+", " ", plain)
    m = re.search(r"The current Survey reports that total distressed property sales \(foreclosures plus short sales\) trended downward to (\d+) percent of total sales from (\d+) percent in August 2011\.", plain)
    rows = []
    if m:
        q = m.group(0)
        src = "NAR (Realtors Confidence Index PDF)"
        rows.append(dict(source=src, url=RCI_URL, geography=US, period="2011-09", metric="distressed_share", value=m.group(1), units="percent", verbatim_quote=q))
        rows.append(dict(source=src, url=RCI_URL, geography=US, period="2011-08", metric="distressed_share", value=m.group(2), units="percent", verbatim_quote=q))
    else:
        print("RCI sentence not found")
    return rows


# ---------------------------------------------------------------- 4. WebSearch extracts
SERIES = {  # extract metric -> (tidy series, units, sa, freq)
    "months_supply": ("nar_months_supply", "months", "NSA inventory / SA sales"),
    "months_supply_revised": ("nar_months_supply", "months", "NSA inventory / SA sales"),
    "inventory": ("nar_inventory", "units", "NSA"),
    "inventory_revised": ("nar_inventory", "units", "NSA"),
    "inventory_precise": ("nar_inventory", "units", "NSA"),
    "median_price": ("nar_median_price", "USD", "NSA"),
    "median_price_firstprint": ("nar_median_price", "USD", "NSA"),
    "median_price_annual": ("nar_median_price", "USD", "NSA"),
    "distressed_share": ("nar_distressed_share", "percent of sales", "NSA"),
    "distressed_share_annual": ("nar_distressed_share", "percent of sales", "NSA"),
    "sales_annual": ("nar_sales_annual", "units", "NSA"),
    "sales_annual_rebenchmarked": ("nar_sales_annual", "units", "NSA"),
    "sales_annual_rebenchmarked_alt": ("nar_sales_annual", "units", "NSA"),
    "median_dom": ("nar_median_dom", "days", "NSA"),
}
PRIORITY = {"months_supply_revised": 1, "inventory_revised": 1, "inventory_precise": 1, "sales_annual_rebenchmarked_alt": 2,
            "sales_annual_rebenchmarked": 1}


# publication dates for URLs without a date in the path (from the search result text / file name)
PUB_OVERRIDE = {
    "34546-homes-are-officially-being-sold-at-the-highest-prices-ever": "2015-07-01",  # "Reports from 2015" (June-2015 data release)
    "3-6-12-Census-Yun.pdf": "2012-03-06",  # NAR (Yun) document dated 3-6-12 in its file name
}


def pub_date(url):
    for k, v in PUB_OVERRIDE.items():
        if k in url:
            return pd.Timestamp(v)
    m = re.search(r"/((?:19|20)\d{2})/(\d{2})(?:/(\d{2}))?", url) or re.search(r"updated-max=(\d{4})-(\d{2})-(\d{2})", url)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
    m = re.search(r"/(\d{4})-(\d{2})(?:-(\d{2}))?/", url)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
    return pd.NaT


def websearch():
    e = pd.read_csv(RAW / "websearch" / "extracts.csv", sep="|", dtype=str, quoting=csv.QUOTE_NONE)
    q = pd.DataFrame(dict(
        source="NAR (via " + e.outlet + "; WebSearch)", url=e.url, retrieved_utc=e.retrieved_utc, geography=US,
        period=e.period, metric=e.metric, value=e.value, units=e.units,
        verbatim_quote="[" + e.quote_type.str.replace("_", " ") + "] " + e.quote))
    rows = []
    for _, r in e.iterrows():
        if r.metric not in SERIES:
            continue
        series, units, sa = SERIES[r.metric]
        v = float(r.value)
        if r.units.startswith("million"):
            v = float(round(v * 1e6))
        freq = "A" if re.fullmatch(r"\d{4}", r.period) else "M"
        date = pd.Timestamp(r.period + ("-01-01" if freq == "A" else "-01"))
        rows.append(dict(tidy_row(date, freq, f"NAR (via {r.outlet})", series, v, units, sa),
                         _pub=pub_date(r.url), _prio=PRIORITY.get(r.metric, 0), _metric=r.metric, _url=r.url))
    d = pd.DataFrame(rows)
    d["_pubn"] = d._pub.fillna(pd.Timestamp("1900-01-01"))
    d = d.sort_values(["series", "date", "_pubn", "_prio"])
    # conflicts log: same series/month with different values
    conf = []
    for (s, dt), g in d.groupby(["series", "date"]):
        if g.value.nunique() > 1:
            keep = g.iloc[-1]
            conf.append(dict(series=s, date=dt.date(), kept=keep.value, kept_url=keep._url,
                             others="; ".join(f"{r.value:g} ({r._url})" for _, r in g.iloc[:-1].iterrows())))
    d = d.drop_duplicates(["series", "date"], keep="last")
    pd.DataFrame(conf).to_csv(RAW / "websearch" / "conflicts_resolved.csv", index=False)
    return q, d.drop(columns=[c for c in d.columns if c.startswith("_")]).to_dict("records"), conf


def main():
    te, te_df = trading_economics()
    gb = greenbook()
    rci_rows = rci()
    q, ws, conf = websearch()
    rq = pd.DataFrame(rci_rows); rq["retrieved_utc"] = lib.VINTAGE
    qf = pd.concat([rq, q], ignore_index=True)[lib.QF_COLS]
    qf.to_csv(RAW / "quoted_figures.csv", index=False)
    # RCI primary rows go into tidy too (they agree with / supersede the outlet extracts for those months)
    rci_tidy = [tidy_row(pd.Timestamp(r["period"] + "-01"), "M", "NAR (Realtors Confidence Index)", "nar_distressed_share",
                         float(r["value"]), "percent of sales", "NSA") for r in rci_rows]
    df = pd.DataFrame(te + gb + ws + rci_tidy)
    # one value per series/date: primary RCI beats outlet extract
    df["_p"] = df.source.str.contains("Confidence").astype(int)
    df = df.sort_values("_p").drop_duplicates(["series", "date", "freq"], keep="last").drop(columns="_p")
    out = lib.write_tidy(df, "f_nar_history")
    print(out.groupby(["series", "freq"]).agg(n=("value", "size"), start=("date", "min"), end=("date", "max")))
    print(f"quoted_figures rows: {len(qf)}; conflicts resolved: {len(conf)}")
    sources_log(out)


def sources_log(out):
    desc = {
        "nar_sales_saar": ("Existing-home sales, total, SAAR (NAR)", TE_URL, "data/raw/nar_history/github/te_existing_home_sales_vechenn.csv",
                           "Trading Economics snapshot of NAR series (LastUpdate 2013-10..2015-04, post-benchmark vintage); identical to second copy te_existing_home_sales_yonghl1018.csv for 2005-2012; 2010-07=3.45M matches NAR Nov-2026 release text."),
        "nar_sf_sales_saar_frb": ("Existing SINGLE-FAMILY home sales, SAAR (NAR, as tabled by FRB staff)", FED + "fomchistorical20XX.htm (Greenbook Part 2)", "data/raw/nar_history/fed/FOMC*gbpt2*.pdf",
                                  "Table 'Private Housing Activity'; latest Greenbook vintage per month kept (pre-Dec-2011-benchmark NAR levels)."),
        "nar_sf_months_supply_frbsa": ("Existing SINGLE-FAMILY months' supply, FRB staff calc = SA inventory / SA sales", FED + "fomchistorical20XX.htm (Greenbook Part 2)", "data/raw/nar_history/fed/FOMC*gbpt2*.pdf",
                                       "NOT NAR's published total months' supply (NAR uses NSA inventory / SA sales, all housing types). Supplementary; do not splice."),
    }
    rows = []
    for (s, f), g in out.groupby(["series", "freq"]):
        if s in desc:
            d, url, raw, note = desc[s]
        else:
            d = {"nar_months_supply": "Existing-home months' supply, total (NAR: NSA inventory / SA sales)",
                 "nar_inventory": "Existing-home inventory for sale, total, end of month (NAR)",
                 "nar_median_price": "Median existing-home price, all housing types (NAR)",
                 "nar_distressed_share": "Distressed sales (foreclosures + short sales) share of sales (NAR RCI)",
                 "nar_sales_annual": "Existing-home sales, annual total (NAR)",
                 "nar_median_dom": "Median days on market, all homes (NAR)"}[s]
            url = "see data/raw/nar_history/quoted_figures.csv (one URL per figure)"
            raw = "data/raw/nar_history/websearch/extracts.csv; data/raw/nar_history/quoted_figures.csv"
            note = ("Figures quoted by outlets (mainly Calculated Risk) retrieved via WebSearch 2026-12-17; "
                    "latest-published value kept per month (see websearch/conflicts_resolved.csv). "
                    "Pre-Dec-2011 inventory/sales levels are pre-benchmark (overstated ~14% for 2007-10).")
        rows.append(dict(source="NAR", series_id=s, description=d, url_or_endpoint=url, pull_date_utc=lib.VINTAGE,
                         frequency=f, units=g.units.iloc[0], sa=g.sa.iloc[0], geography=US,
                         coverage_start=g.date.min().date(), coverage_end=g.date.max().date(), raw_file=raw,
                         notes=note + f" n={len(g)}"))
    pd.DataFrame(rows).to_csv(lib.ROOT / "data" / "sources_log_f.csv", index=False)


if __name__ == "__main__":
    main()
