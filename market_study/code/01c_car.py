"""01c_car.py -- California Association of REALTORS (C.A.R.) pull.

The historical spreadsheets linked from https://www.car.org/marketdata/data/housingdata
(median prices, sales % changes, UII, median time on market, HAI history, full Excel)
are hosted on carorg.sharepoint.com, which the sandbox proxy blocks (HTTP 403).
Substitute: every monthly sales-and-price and quarterly HAI news release still on
www.car.org (2025 and 2026 release archives). Each sales release carries county tables for
the current month, the prior month and the same month a year earlier, so the scrape
covers roughly the 12 months before the first archived release through the latest one.

Outputs
  data/raw/car/...                     raw html (immutable)
  data/clean/c_car_monthly.parquet/.csv     county/region/state monthly (long)
  data/clean/c_car_hai_quarterly.parquet/.csv  HAI by county quarterly (long)
Run: python3 -I code/01c_car.py [--refresh]
"""
import importlib.util, io, re, pathlib, html as htmlmod
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)

BASE = "https://www.car.org"
RAWD = lib.RAW / "car"
RAWD.mkdir(parents=True, exist_ok=True)
NOTFOUND_MAX = 170_000  # car.org serves a ~161 KB "page not found" shell with HTTP 200

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8,
          "sep": 9, "oct": 10, "nov": 11, "dec": 12}

SOCAL_FOCUS = {"Los Angeles", "Orange", "San Diego", "Riverside", "San Bernardino", "Ventura"}


def page(path, name, refresh=None):
    p = RAWD / name
    got = lib.fetch(BASE + path, p, refresh=refresh)
    if got is None:
        return None
    if p.stat().st_size < NOTFOUND_MAX and "articleCopy" not in p.read_text(errors="ignore"):
        return None
    return p


def parse_month(s):
    """'Oct.  2026' / 'Sept. 2026' / 'Oct-26' -> Timestamp month start."""
    s = str(s).strip()
    m = re.match(r"([A-Za-z]+)\.?[\s\-]+(\d{2,4})", s)
    if not m:
        return None
    mon = MONTHS.get(m.group(1)[:3].lower())
    yr = int(m.group(2)); yr = yr + 2000 if yr < 100 else yr
    return pd.Timestamp(yr, mon, 1) if mon else None


def parse_quarter(s):
    s = re.sub(r"\s+", " ", str(s)).strip()
    m = re.match(r"(\d)\s*(?:st|nd|rd|th)?\s*Qtr\.?\s*(\d{4})", s) or re.match(r"Qtr\.?\s*(\d)\s+(\d{4})", s) \
        or re.match(r"Q(\d)\s*-?\s*(\d{4})", s)
    if not m:
        return None
    return pd.Timestamp(int(m.group(2)), 3 * (int(m.group(1)) - 1) + 1, 1)


def num(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    s = str(x).replace("$", "").replace(",", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def geo_of(name, section):
    n = re.sub(r"\s+", " ", str(name)).strip()
    if re.match(r"(Calif|CA\b)", n) and re.search(r"single|SFH", n, re.I):
        return "state", "California", "sfh"
    if re.match(r"(Calif|CA\b)", n) and re.search(r"condo", n, re.I):
        return "state", "California", "condo"
    regions = {"Los Angeles Metro Area": "Los Angeles Metro Area (C.A.R. 5-county)",
               "Los Angeles Metropolitan Area": "Los Angeles Metro Area (C.A.R. 5-county)",
               "Central Coast": "Central Coast (C.A.R. region)", "Central Valley": "Central Valley (C.A.R. region)",
               "Far North": "Far North (C.A.R. region)", "Inland Empire": "Inland Empire (C.A.R. region)",
               "San Francisco Bay Area": "San Francisco Bay Area (C.A.R. region)",
               "San Franciso Bay Area": "San Francisco Bay Area (C.A.R. region)",
               "S.F. Bay Area": "San Francisco Bay Area (C.A.R. region)",
               "Southern California": "Southern California (C.A.R. region)"}
    if section == "top" and n in regions:
        return "metro", regions[n], "sfh"
    n = n.replace("Contra-Costa", "Contra Costa")
    return "county", f"{n} County, CA", "sfh"


def tidy_rows(df_tbl, kind, release_date):
    """Parse a release table into long rows. kind in {'price','uii','hai'}"""
    rows = []
    h0 = [i for i in range(min(4, len(df_tbl))) if re.search(r"state/region", str(df_tbl.iloc[i, 0]), re.I)]
    if not h0:
        return rows
    h0 = h0[0]
    hdr = df_tbl.iloc[h0].tolist()
    if kind == "hai":
        dates = [parse_quarter(h) for h in hdr]
    else:
        dates = [parse_month(h) for h in hdr]
    section = "top"
    region_headers = {"San Francisco Bay Area", "Southern California", "Central Coast", "Central Valley",
                      "Far North", "Other Calif. Counties", "Other Counties"}
    seen_counties = False
    for i in range(h0 + 1, len(df_tbl)):
        r = df_tbl.iloc[i].tolist()
        name = re.sub(r"\s+", " ", str(r[0])).strip()
        if name in ("nan", "") or name.startswith("r =") or name.startswith("NA ="):
            continue
        vals = [num(v) for v in r[1:]]
        if all(v is None for v in vals):
            # section header row (e.g. 'San Francisco Bay Area' preceding counties)
            section = "county"; seen_counties = True
            continue
        if name in region_headers and section == "county":
            continue
        if seen_counties:
            section = "county"
        geo_level, geo, ptype = geo_of(name, section)
        if kind == "price":
            # cols: cur, prior, (r), yearago, (r), price mtm, price yty, sales mtm, sales yty
            ci = [j for j, d in enumerate(dates) if d is not None]
            for j in ci:
                v = num(r[j])
                if v is not None:
                    rows.append(dict(date=dates[j], geo_level=geo_level, geo=geo,
                                     series=f"car_median_price_{ptype}", value=v, units="USD", sa="NSA"))
            labels = [str(h) for h in hdr]
            done = set()
            for j, h in enumerate(labels):
                key = None
                if "Sales MTM" in h: key = "mom"
                if "Sales YTY" in h: key = "yoy"
                if key and key not in done:
                    done.add(key)
                    v = num(r[j])
                    if v is not None:
                        rows.append(dict(date=dates[ci[0]], geo_level=geo_level, geo=geo,
                                         series=f"car_sales_pct_chg_{key}_{ptype}", value=v, units="percent",
                                         sa="SA" if (geo == "California" and ptype == "sfh") else "NSA"))
        elif kind == "uii":
            # cols: UII cur, prior, nan, yearago, nan, DOM cur, prior, nan, yearago, nan
            # first block of date columns = UII, second block (first date repeats) = median time on market
            first = next(d for d in dates if d is not None)
            block, seen_other, blk = [], False, 0
            for d in dates:
                if d is not None and d != first:
                    seen_other = True
                if d == first and seen_other:
                    blk = 1; seen_other = False
                block.append(blk)
            for j, d in enumerate(dates):
                if d is None:
                    continue
                v = num(r[j])
                if v is None:
                    continue
                s = "car_unsold_inventory_index" if block[j] == 0 else "car_median_time_on_market"
                units = "months" if s.startswith("car_unsold") else "days"
                rows.append(dict(date=d, geo_level=geo_level, geo=geo, series=f"{s}_{ptype}", value=v,
                                 units=units, sa="NSA"))
        elif kind == "hai":
            for j, d in enumerate(dates):
                if d is None:
                    continue
                v = num(r[j])
                if v is not None:
                    rows.append(dict(date=d, geo_level=geo_level, geo=geo, series=f"car_hai_{ptype}", value=v,
                                     units="percent of households", sa="NSA"))
            dd = [d for d in dates if d is not None]
            if not dd:
                continue
            d0 = dd[0]
            for j, h in enumerate(hdr):
                h = str(h)
                key = ("hai_median_price" if h.startswith("Median Home Price") else
                       "hai_monthly_payment_piti" if h.startswith("Monthly Payment") else
                       "hai_min_qualifying_income" if h.startswith("Minimum Qualifying") else None)
                if key:
                    v = num(r[j])
                    if v is not None:
                        rows.append(dict(date=d0, geo_level=geo_level, geo=geo, series=f"car_{key}_{ptype}",
                                         value=v, units="USD", sa="NSA"))
    for x in rows:
        x["release_date"] = release_date
    return rows


def release_text(path):
    t = path.read_text(errors="ignore")
    i = t.find('<div class="articleContent">'); t = t[i:] if i >= 0 else t
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", htmlmod.unescape(t)).strip()


def release_date_of(txt):
    m = re.search(r"For release:\s*([A-Z][a-z]+\.? \d{1,2}, \d{4})", txt)
    if m:
        try:
            return pd.Timestamp(pd.to_datetime(m.group(1).replace("Sept.", "Sep.").replace(".", ""), format="mixed"))
        except Exception:
            return None
    return None


MONTHNAMES = "January|February|March|April|May|June|July|August|September|October|November|December"


def text_rows(txt, data_month, release_date):
    """Statewide headline values from release text (SAAR sales level, sale-to-list, DOM)."""
    rows = []
    m = re.search(r"(?:totaled|reached a seasonally adjusted annualized rate of)\s+([\d,]+)\s+(?:units\s+)?in\s+(" + MONTHNAMES + ")", txt)
    if m:
        rows.append(dict(date=data_month, series="car_sales_saar_sfh", value=num(m.group(1)), units="units, SAAR", sa="SA"))
    m = re.search(r"from\s+([\d,]{6,})\s+in\s+(" + MONTHNAMES + r")(?:\s+and\s+(?:down|up).{0,40}?from\s+([\d,]{6,})\s+in\s+(" + MONTHNAMES + r")\s+(\d{4}))?", txt)
    if m and m.group(3):
        yago = pd.Timestamp(int(m.group(5)), list(MONTHS.values())[[k for k in MONTHS].index(m.group(4)[:3].lower())], 1)
        rows.append(dict(date=yago, series="car_sales_saar_sfh", value=num(m.group(3)), units="units, SAAR", sa="SA"))
    m = re.search(r"sales-price-to-list-price ratio\*?\s+was\s+([\d.]+)\s+percent in\s+(" + MONTHNAMES + r")\s+(\d{4})\s+and\s+([\d.]+)\s+percent in\s+(" + MONTHNAMES + r")\s+(\d{4})", txt)
    if m:
        for v, mo, yr in ((m.group(1), m.group(2), m.group(3)), (m.group(4), m.group(5), m.group(6))):
            rows.append(dict(date=pd.Timestamp(int(yr), MONTHS[mo[:3].lower()], 1), series="car_sale_to_list_ratio_sfh",
                             value=num(v), units="percent (sale price / original list price)", sa="NSA"))
    m = re.search(r"median price per square foot\*{0,2} for an existing single-family home was \$([\d,]+), (?:up|down) from \$([\d,]+) in (" + MONTHNAMES + r") a year ago", txt)
    if m:
        rows.append(dict(date=data_month, series="car_median_price_per_sqft_sfh", value=num(m.group(1)), units="USD per sq ft", sa="NSA"))
        rows.append(dict(date=data_month - pd.DateOffset(years=1), series="car_median_price_per_sqft_sfh", value=num(m.group(2)), units="USD per sq ft", sa="NSA"))
    for x in rows:
        x.update(geo_level="state", geo="California", release_date=release_date)
    return rows


def main():
    idx = page("/news-events/mediacenter/newsreleases", "newsreleases_index.html", refresh=True)
    links = sorted(set(re.findall(r'href="(/en/news-events/mediacenter/newsreleases/(\d{4})releases/([^"]+))"',
                                  idx.read_text(errors="ignore"))))
    # Also try the not-yet-linked November 2026 release (scheduled ~Dec 17, 2026)
    extra = [("/en/news-events/mediacenter/newsreleases/2026releases/" + s, "2026", s)
             for s in ("November2026sales", "nov2026sales", "november2026sales")]
    for p, nm in (("/marketdata/data/housingdata", "housingdata_page.html"),
                  ("/marketdata/data/countysalesactivity", "countysalesactivity_page.html"),
                  ("/marketdata/data/haitraditional", "haitraditional_page.html"),
                  ("/marketdata/data/marketforecast", "marketforecast_page.html"),
                  ("/marketdata/data", "marketdata_page.html")):
        page(p, nm, refresh=True)

    rows, srows, hrows, got = [], [], [], []
    for path, yr, slug in links + extra:
        low = slug.lower()
        is_sales = "sales" in low and "consumer" not in low
        is_hai = "hai" in low and "ethnicity" not in low
        is_fc = "forecast" in low
        if not (is_sales or is_hai or is_fc):
            continue
        p = page(path.replace("/en", "", 1), f"releases/{yr}/{slug}.html",
                 refresh=(lib.REFRESH or slug in [e[2] for e in extra]))
        if p is None:
            continue
        got.append((yr, slug, p))
        if not (is_sales or is_hai):
            continue
        txt = release_text(p)
        rdate = release_date_of(txt)
        try:
            tbls = pd.read_html(io.StringIO(p.read_text(errors="ignore")))
        except ValueError:
            continue
        for t in tbls:
            top = " ".join(map(str, t.iloc[0].tolist())) + " " + " ".join(map(str, t.iloc[1].tolist()))
            if re.search(r"Median (Sold|Sales) Price", top):
                rr = tidy_rows(t, "price", rdate); rows += rr
                dm = rr[0]["date"] if rr else None
                if dm is not None:
                    srows += text_rows(txt, dm, rdate)
            elif "Unsold Inventory" in top:
                rows += tidy_rows(t, "uii", rdate)
            elif "Housing Affordability" in top or re.search(r"Qtr", top):
                hrows += tidy_rows(t, "hai", rdate)

    def finalize(rr, freq):
        df = pd.DataFrame(rr)
        if df.empty:
            return df
        df = df.sort_values("release_date").drop_duplicates(["date", "geo", "series"], keep="last")
        df["freq"] = freq; df["source"] = "CAR"
        return df

    mon = finalize(rows + srows, "M")
    hai = finalize(hrows, "Q")
    lib.write_tidy(mon, "c_car_monthly")
    lib.write_tidy(hai, "c_car_hai_quarterly")
    print("releases fetched:", len(got))
    for nm, d in (("monthly", mon), ("hai", hai)):
        print(nm, d.shape, d["date"].min(), d["date"].max(), d["series"].nunique(), d["geo"].nunique())
    (RAWD / "releases_fetched.txt").write_text("\n".join(f"{y}\t{s}\t{p.relative_to(lib.ROOT)}" for y, s, p in got))


if __name__ == "__main__":
    main()
