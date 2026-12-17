"""01c_nar.py -- National Association of REALTORS (NAR) public data pull.

NAR's public pages give only the latest release PDFs (13 months plus 3 annual averages).
The full historical existing-home sales file is sold in the REALTOR Store (restricted, see gaps_c.md).
This script downloads every PDF linked from the EHS, Pending Home Sales and RCI pages,
parses the tables with pdftotext -layout, and writes:
  data/clean/c_nar_monthly.parquet/.csv  (EHS SAAR sales, NSA sales, inventory, months supply,
      median and mean price, SF/condo splits, PHSI, RCI indicators; US + 4 census regions)
  data/clean/c_nar_annual.parquet/.csv   (annual figures shown in the same PDFs)
Run: python3 -I code/01c_nar.py [--refresh]
"""
import importlib.util, pathlib, re, subprocess
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)

BASE = "https://www.nar.realtor"
RAWD = lib.RAW / "nar"
PAGES = {
    "existing-home-sales": "/research-and-statistics/housing-statistics/existing-home-sales",
    "pending-home-sales": "/research-and-statistics/housing-statistics/pending-home-sales",
    "realtors-confidence-index": "/research-and-statistics/research-reports/realtors-confidence-index",
    "metro-prices": "/research-and-statistics/housing-statistics/metropolitan-median-area-prices-and-affordability",
}
MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
REG = ["United States", "Northeast", "Midwest", "South", "West"]


def pdftext(p):
    return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout


def n(s):
    s = s.replace(",", "").replace("$", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def geo(i):
    return ("nation", "United States") if i == 0 else ("region", f"{REG[i]} (Census region)")


ROW = re.compile(r"^\s*(\d{4})?\s*(Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)\w*\s*[rp]?\s+(.*)$")


def parse_monthly_block(lines, start_year=None):
    """Yield (date, [numbers]) for month rows; carry year forward."""
    yr = start_year
    out = []
    for ln in lines:
        m = ROW.match(ln)
        if not m:
            continue
        if m.group(1):
            yr = int(m.group(1))
        if yr is None:
            continue
        nums = [n(x) for x in re.findall(r"\$?[\d,]+(?:\.\d+)?", m.group(3))]
        out.append((pd.Timestamp(yr, MON[m.group(2)[:3].lower()], 1), nums))
    return out


def parse_annual_block(lines):
    out = []
    for ln in lines:
        m = re.match(r"^\s*(\d{4})\s+(\$?[\d,]+.*)$", ln)
        if m and not re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", ln):
            nums = [n(x) for x in re.findall(r"\$?[\d,]+(?:\.\d+)?", m.group(2))]
            out.append((pd.Timestamp(int(m.group(1)), 1, 1), nums))
    return out


def split_sections(txt, marker):
    i = txt.find(marker)
    return (txt[:i], txt[i:]) if i >= 0 else (txt, "")


def ehs_tables(txt, prefix, mrows, arows):
    """EHS overview / single-family / condo PDF: sales table then price table."""
    sales, price = split_sections(txt, "Sales Price of Existing")
    L = sales.splitlines()
    for d, v in parse_monthly_block(L):
        if len(v) >= 12:
            for i in range(5):
                g = geo(i)
                mrows.append(dict(date=d, geo_level=g[0], geo=g[1], series=f"nar_{prefix}sales_saar", value=v[i], units="units, SAAR", sa="SA"))
                mrows.append(dict(date=d, geo_level=g[0], geo=g[1], series=f"nar_{prefix}sales_nsa", value=v[5 + i], units="units, monthly NSA", sa="NSA"))
            mrows.append(dict(date=d, geo_level="nation", geo="United States", series=f"nar_{prefix}inventory", value=v[10], units="units", sa="NSA"))
            mrows.append(dict(date=d, geo_level="nation", geo="United States", series=f"nar_{prefix}months_supply", value=v[11], units="months (NSA inventory / SAAR sales)", sa="NSA"))
    for d, v in parse_annual_block(L):
        if len(v) >= 5:
            for i in range(5):
                g = geo(i)
                arows.append(dict(date=d, geo_level=g[0], geo=g[1], series=f"nar_{prefix}sales", value=v[i], units="units", sa="NSA"))
            if len(v) >= 7:
                arows.append(dict(date=d, geo_level="nation", geo="United States", series=f"nar_{prefix}inventory_dec", value=v[5], units="units (December)", sa="NSA"))
                arows.append(dict(date=d, geo_level="nation", geo="United States", series=f"nar_{prefix}months_supply_dec", value=v[6], units="months (December)", sa="NSA"))
    # price section may contain Median and Average blocks
    for label, key in (("Median", "median_price"), ("Average", "mean_price"), ("Mean", "mean_price")):
        pass
    P = price.splitlines()
    kind = "median_price"
    for ln in P:
        if re.search(r"\bAverage\b|\bMean\b", ln) and not re.search(r"\d{4}", ln):
            kind = "mean_price"
        if re.search(r"^\s*Median\s*$", ln):
            kind = "median_price"
        m = ROW.match(ln)
        if m:
            pass
    # parse months with kind tracking
    kind = "median_price"; yr = None
    for ln in P:
        if re.search(r"\b(Average|Mean)\b", ln) and not ROW.match(ln):
            kind = "mean_price"
        m = ROW.match(ln)
        if m:
            if m.group(1):
                yr = int(m.group(1))
            v = [n(x) for x in re.findall(r"\$?[\d,]+(?:\.\d+)?", m.group(3))]
            if yr and len(v) >= 5:
                d = pd.Timestamp(yr, MON[m.group(2)[:3].lower()], 1)
                for i in range(5):
                    g = geo(i)
                    mrows.append(dict(date=d, geo_level=g[0], geo=g[1], series=f"nar_{prefix}{kind}", value=v[i], units="USD", sa="NSA"))
            continue
        a = re.match(r"^\s*(\d{4})\s+(\$?[\d,]+.*)$", ln)
        if a:
            v = [n(x) for x in re.findall(r"\$?[\d,]+(?:\.\d+)?", a.group(2))]
            if len(v) >= 5:
                for i in range(5):
                    g = geo(i)
                    arows.append(dict(date=pd.Timestamp(int(a.group(1)), 1, 1), geo_level=g[0], geo=g[1], series=f"nar_{prefix}{kind}", value=v[i], units="USD", sa="NSA"))


def phs_tables(txt, mrows, arows):
    for d, v in parse_monthly_block(txt.splitlines()):
        if len(v) >= 10:
            for i in range(5):
                g = geo(i)
                mrows.append(dict(date=d, geo_level=g[0], geo=g[1], series="nar_pending_home_sales_index_sa", value=v[i], units="index (2001=100)", sa="SA"))
                mrows.append(dict(date=d, geo_level=g[0], geo=g[1], series="nar_pending_home_sales_index_nsa", value=v[5 + i], units="index (2001=100)", sa="NSA"))
    for d, v in parse_annual_block(txt.splitlines()):
        if len(v) >= 5:
            for i in range(5):
                g = geo(i)
                arows.append(dict(date=d, geo_level=g[0], geo=g[1], series="nar_pending_home_sales_index", value=v[i], units="index (2001=100)", sa="NSA"))


RCI_MAP = {
    "Median days on market": ("nar_rci_median_dom", "days"),
    "First-time home buyers, as percent of sales": ("nar_rci_first_time_buyer_share", "percent of sales"),
    "Cash sales, as percent of sales": ("nar_rci_cash_share", "percent of sales"),
    "Distressed sales, as percent of sales": ("nar_rci_distressed_share", "percent of sales"),
    "Percent of properties sold above the list price": ("nar_rci_sold_above_list_share", "percent of properties"),
    "Sales for non-primary residence use": ("nar_rci_non_primary_share", "percent of sales"),
    "Average number of offers received": ("nar_rci_avg_offers", "offers"),
    "Median days to close": ("nar_rci_median_days_to_close", "days"),
    "Percent of contracts in the past 3 months that were terminated": ("nar_rci_contracts_terminated_share", "percent of contracts"),
}


def rci_table(txt, mrows):
    m = re.search(r"KEY MARKET INDICATORS\s+([A-Z]{3})\s*['’‘](\d{2})\s+([A-Z]{3})\s*['’‘](\d{2})\s+([A-Z]{3})\s*['’‘](\d{2})", txt)
    if not m:
        return
    ds = [pd.Timestamp(2000 + int(m.group(k + 1)), MON[m.group(k).lower()[:3]], 1) for k in (1, 3, 5)]
    for ln in txt.splitlines():
        for lab, (ser, units) in RCI_MAP.items():
            if ln.strip().startswith(lab):
                vals = re.findall(r"(\d+(?:\.\d+)?)%?", ln[len(lab) + ln.find(lab):])
                vals = [float(x) for x in vals][-3:]
                if len(vals) == 3:
                    for d, v in zip(ds, vals):
                        mrows.append(dict(date=d, geo_level="nation", geo="United States", series=ser, value=v, units=units, sa="NSA"))


def months_supply_sa(txt, mrows):
    yr = None
    for ln in txt.splitlines():
        m = re.match(r"^\s*(\d{4})?\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s*[rp]?\s+([\d.]+)\s*$", ln)
        if m:
            if m.group(1):
                yr = int(m.group(1))
            if yr is None or float(m.group(3)) > 100:
                continue
            mrows.append(dict(date=pd.Timestamp(yr, MON[m.group(2)[:3].lower()], 1), geo_level="nation", geo="United States",
                              series="nar_sf_months_supply_sa", value=float(m.group(3)), units="months (SA inventory / SA sales)", sa="SA"))


METRO_FOCUS = ("U.S.", "Anaheim-Santa Ana-Irvine, CA", "Los Angeles-Long Beach-Glendale, CA",
               "Oxnard-Thousand Oaks-Ventura, CA", "Riverside-San Bernardino-Ontario, CA", "San Diego-Carlsbad, CA",
               "Los Angeles-Long Beach-Anaheim, CA", "San Diego-Chula Vista-Carlsbad, CA")


def metro_prices(txt, kind, qrows, arows):
    labels = None
    for ln in txt.splitlines():
        if "Metropolitan Area" in ln and re.search(r"\d{4}", ln):
            labels = re.findall(r"(\d{4}(?:\.[IV]+)?)", ln)
            continue
        if not labels:
            continue
        for m in METRO_FOCUS:
            if re.search(r"(^|\s)" + re.escape(m) + r"\s", ln):
                tail = ln[ln.find(m) + len(m):]
                vals = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?)(?!%)\b(?!%)", tail)]
                vals = [v for v in re.findall(r"(-?[\d.]+%?)", tail) if not v.endswith("%")]
                vals = [float(v) for v in vals][:len(labels)]
                g = ("nation", "United States") if m == "U.S." else ("metro", m)
                for lab, v in zip(labels, vals):
                    if "." in lab:
                        y, q = lab.split("."); qn = {"I": 1, "II": 2, "III": 3, "IV": 4}[q]
                        qrows.append(dict(date=pd.Timestamp(int(y), 3 * qn - 2, 1), geo_level=g[0], geo=g[1],
                                          series=f"nar_metro_median_price_{kind}", value=v * 1000, units="USD", sa="NSA"))
                    else:
                        arows.append(dict(date=pd.Timestamp(int(lab), 1, 1), geo_level=g[0], geo=g[1],
                                          series=f"nar_metro_median_price_{kind}", value=v * 1000, units="USD", sa="NSA"))


def main():
    pdfs = {}
    for k, path in PAGES.items():
        p = lib.fetch(BASE + path, RAWD / f"page_{k}.html", refresh=True)
        if p is None:
            continue
        for u in sorted(set(re.findall(r"/sites/default/files/20\d\d-\d\d/[^\"\\ ]+?\.(?:pdf|xlsx?)", p.read_text(errors="ignore")))):
            if any(t in u for t in ("ehs-", "phs-", "realtors-confidence-index", "metro", "county")):
                pdfs[u.rsplit("/", 1)[1]] = BASE + u
    got = {}
    for name, url in pdfs.items():
        p = lib.fetch(url, RAWD / name)
        if p is not None:
            got[name] = (url, p)
    mrows, arows, qrows = [], [], []
    for name, (url, p) in got.items():
        txt = pdftext(p)
        if "-overview-" in name:
            ehs_tables(txt, "", mrows, arows)
        elif "-single-family-only-" in name:
            ehs_tables(txt, "sf_", mrows, arows)
        elif "-condo-co-op-" in name and "breakouts" not in name:
            ehs_tables(txt, "condo_", mrows, arows)
        elif "-average-price-" in name:
            pass  # mean prices also appear in overview; parsed separately below if present
        elif name.startswith("phs-"):
            phs_tables(txt, mrows, arows)
        elif "realtors-confidence-index" in name:
            rci_table(txt, mrows)
        elif name.startswith("metro-home-prices") and "ranked" not in name:
            metro_prices(txt, "condo" if "condo" in name else "sf", qrows, arows)
        elif "supplemental" in name:
            months_supply_sa(txt, mrows)
    for nm, rows, fq in (("c_nar_monthly", mrows, "M"), ("c_nar_annual", arows, "A"), ("c_nar_metro_quarterly", qrows, "Q")):
        df = pd.DataFrame(rows).drop_duplicates(["date", "geo", "series"], keep="last")
        df["freq"] = fq; df["source"] = "NAR"
        df = lib.write_tidy(df, nm)
        print(nm, df.shape, df.date.min(), df.date.max()); print(df.groupby("series").date.agg(["min", "max", "size"]))
    (RAWD / "files_fetched.txt").write_text("\n".join(f"{k}\t{v[0]}" for k, v in got.items()))


if __name__ == "__main__":
    main()
