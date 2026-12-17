"""01c_attom.py -- ATTOM U.S. Foreclosure Market Reports (www.attomdata.com).

1. Crawls the ATTOM foreclosure news category pages, collects every year-end, mid-year,
   quarterly and monthly U.S. Foreclosure Market Report URL, downloads each page (raw html).
2. Extracts headline sentences (US filings, starts, REOs, foreclosure rate; California counts and
   rates where the report names California) verbatim -> data/raw/attom/quoted_figures.csv
3. Builds tidy series:
   c_attom_annual  : US annual filings / rate 2005-2025 transcribed from the data labels of ATTOM's
                     chart "U.S. Historical Foreclosure Activity and Rates" (raw/attom/
                     us_historical_foreclosure_activity_2005_2025_chart.png, from the Year-End 2025 report),
                     cross-checked against the year-end report texts; plus annual starts/REOs stated in
                     year-end report texts.
   c_attom_monthly : US monthly filings, starts, REOs, 1-in-N rate and CA starts/REOs where reported.
Run: python3 -I code/01c_attom.py [--refresh]
"""
import importlib.util, pathlib, re, html as htmlmod
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)

RAWD = lib.RAW / "attom"
CHART_URL = "https://www.attomdata.com/wp-content/uploads/2026/01/U.S.-Historical-Foreclosure-Activity-and-Rates-2005-2025-Chart-Final-scaled.png"
CHART_FILE = RAWD / "us_historical_foreclosure_activity_2005_2025_chart.png"
YE2025 = "https://www.attomdata.com/news/market-trends/foreclosures/2025-year-end-foreclosure-market-report/"

# Data labels printed on the chart image above (bars = U.S. properties with foreclosure filings;
# line = foreclosure rate, pct of housing units). Transcribed from the chart's own labels, not estimated.
CHART_LABELS = {
    2005: (532833, 0.46), 2006: (717522, 0.58), 2007: (1285873, 1.03), 2008: (2330483, 1.84),
    2009: (2824674, 2.21), 2010: (2871891, 2.23), 2011: (1887777, 1.45), 2012: (1836634, 1.39),
    2013: (1361795, 1.04), 2014: (1117426, 0.85), 2015: (1083572, 0.82), 2016: (933045, 0.70),
    2017: (676535, 0.51), 2018: (624753, 0.47), 2019: (493066, 0.36), 2020: (214323, 0.16),
    2021: (151153, 0.11), 2022: (324237, 0.23), 2023: (357062, 0.26), 2024: (322103, 0.23),
    2025: (367460, 0.26),
}
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
MNUM = {m: i for i, m in enumerate(MONTHS.split("|"), 1)}


def article_text(p):
    t = p.read_text(errors="ignore")
    i, j = t.find("<article"), t.find("</article>")
    if i > 0 and j > i:
        t = t[i:j]
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", htmlmod.unescape(t)).strip()
    k = t.find("Report methodology")
    return t[:k] if k > 0 else t


def sentences(t):
    return re.split(r"(?<!U\.S\.)(?<!Calif\.)(?<=[.])\s+(?=[A-Z“\"])", t)


def crawl():
    links = set()
    for i in range(1, 40):
        u = "https://www.attomdata.com/news/category/foreclosures/" + ("" if i == 1 else f"page/{i}/")
        p = lib.fetch(u, RAWD / "category" / f"foreclosures_p{i}.html")
        if p is None:
            break
        new = set(re.findall(r'href="(https://www\.attomdata\.com/news/[^"#?]+/)"', p.read_text(errors="ignore")))
        links |= new
    keep = [u for u in links if re.search(r"(year-end|mid-year|midyear|foreclosure-market-report)", u)
            and "avg-days" not in u and "home-sales" not in u and "figuresfriday" not in u]
    return sorted(keep)


def num(s):
    return float(s.replace(",", ""))


def main():
    RAWD.mkdir(parents=True, exist_ok=True)
    lib.fetch(CHART_URL, CHART_FILE)
    urls = crawl()
    quotes, ann, mon = [], [], []
    for u in urls:
        slug = u.rstrip("/").rsplit("/", 1)[1]
        p = lib.fetch(u, RAWD / "reports" / f"{slug}.html")
        if p is None:
            continue
        t = article_text(p)
        is_ye = bool(re.search(r"year-end", slug))
        rm = re.search(r"released its (" + MONTHS + r") (\d{4}) U\.S\. Foreclosure Market Report", t) or \
            re.search(r"(?i)^(" + MONTHS + r")-(\d{4})-foreclosure-market-report", slug)
        rep_month = pd.Timestamp(int(rm.group(2)), MNUM[rm.group(1).title()], 1) if rm else None
        for s in sentences(t):
            # ---------- annual (year-end) ----------
            if is_ye:
                m = re.search(r"(?:were reported on|reported on|filings .{0,80}? on) ([\d,]{6,}) U\.S\. properties in (\d{4})", s)
                if m:
                    ann.append(("attom_properties_with_foreclosure_filings", int(m.group(2)), num(m.group(1)), "properties", u))
                    quotes.append(("United States", m.group(2), "properties with foreclosure filings (annual)", m.group(1), "properties", s, u))
                m = re.search(r"(?:Lenders|lenders) (?:started|initiated) (?:the )?foreclosure (?:process )?on ([\d,]{6,}) U\.S\. properties in (\d{4})", s)
                if m:
                    ann.append(("attom_foreclosure_starts", int(m.group(2)), num(m.group(1)), "properties", u))
                    quotes.append(("United States", m.group(2), "foreclosure starts (annual)", m.group(1), "properties", s, u))
                m = re.search(r"(?:Lenders|lenders) repossessed ([\d,]{5,}) (?:U\.S\. )?properties .{0,60}?in (\d{4})", s)
                if m:
                    ann.append(("attom_reo_completed_foreclosures", int(m.group(2)), num(m.group(1)), "properties", u))
                    quotes.append(("United States", m.group(2), "bank repossessions REO (annual)", m.group(1), "properties", s, u))
                m = re.search(r"A total of ([\d,]{6,}) U\.S\. properties started the foreclosure process in (\d{4})", s)
                if m:
                    ann.append(("attom_foreclosure_starts", int(m.group(2)), num(m.group(1)), "properties", u))
                    quotes.append(("United States", m.group(2), "foreclosure starts (annual)", m.group(1), "properties", s, u))
                m = re.search(r"A total of ([\d,]{6,}) U\.S\. properties were repossessed by lenders \(REO\) in (\d{4})", s)
                if m:
                    ann.append(("attom_reo_completed_foreclosures", int(m.group(2)), num(m.group(1)), "properties", u))
                    quotes.append(("United States", m.group(2), "bank repossessions REO (annual)", m.group(1), "properties", s, u))
                m = re.search(r"peak of ([\d,]{7,}) (?:foreclosure starts )?in (2009)", s)
                if m and re.search(r"foreclosure (process|starts)", s):
                    ann.append(("attom_foreclosure_starts", 2009, num(m.group(1)), "properties", u))
                m = re.search(r"peak of ([\d,]{7,}) (?:REOs )?in (2010)", s)
                if m and re.search(r"repossess|REO", s):
                    ann.append(("attom_reo_completed_foreclosures", 2010, num(m.group(1)), "properties", u))
                m = re.search(r"represented ([\d.]+) percent of all U\.S\. housing units", s)
                yy = re.search(r"in (\d{4}) represented", s)
                if m and yy:
                    ann.append(("attom_foreclosure_rate_pct_housing_units", int(yy.group(1)), float(m.group(1)), "percent of housing units", u))
                    quotes.append(("United States", yy.group(1), "foreclosure rate (annual, pct of housing units)", m.group(1), "percent", s, u))
                if re.search(r"peak", s) and re.search(r"20(0[5-9]|1[0-2])", s):
                    quotes.append(("United States", "peak (see quote)", "historical peak comparison", "", "", s, u))
                if "California" in s and re.search(r"foreclosure starts|REOs|housing units", s):
                    for kind, pat, units in (("foreclosure starts (annual)", r"California \(([\d,]+) foreclosure starts\)", "properties"),
                                             ("REOs (annual)", r"California \(([\d,]+) REOs\)", "properties"),
                                             ("foreclosure rate 1 in N housing units (annual)", r"California \((?:1|one) in every ([\d,]+) housing units", "housing units per filing")):
                        m = re.search(pat, s)
                        yr = re.search(r"in (\d{4})", s)
                        if m and yr:
                            quotes.append(("California", yr.group(1), kind, m.group(1), units, s, u))
            # ---------- monthly ----------
            m = re.search(r"total of ([\d,]+) U\.S\. properties with foreclosure filings", s)
            mm = re.search(r"released its (" + MONTHS + r") (\d{4}) U\.S\. Foreclosure Market Report", s)
            if m and mm:
                d = pd.Timestamp(int(mm.group(2)), MNUM[mm.group(1)], 1)
                mon.append(("attom_properties_with_foreclosure_filings", d, num(m.group(1)), "properties", "United States", u))
                quotes.append(("United States", d.strftime("%Y-%m"), "properties with foreclosure filings (month)", m.group(1), "properties", s, u))
            m = re.search(r"(?:started|initiated) the foreclosure process on ([\d,]+) U\.S\. properties in (" + MONTHS + r") (\d{4})", s)
            if m:
                d = pd.Timestamp(int(m.group(3)), MNUM[m.group(2)], 1)
                mon.append(("attom_foreclosure_starts", d, num(m.group(1)), "properties", "United States", u))
                quotes.append(("United States", d.strftime("%Y-%m"), "foreclosure starts (month)", m.group(1), "properties", s, u))
            m = re.search(r"repossessed ([\d,]+) U\.S\. properties through (?:completed )?foreclosures? \(REOs?\) in (" + MONTHS + r") (\d{4})", s)
            if m:
                d = pd.Timestamp(int(m.group(3)), MNUM[m.group(2)], 1)
                mon.append(("attom_reo_completed_foreclosures", d, num(m.group(1)), "properties", "United States", u))
                quotes.append(("United States", d.strftime("%Y-%m"), "REOs (month)", m.group(1), "properties", s, u))
            m = re.search(r"Nationwide,? (?:in (" + MONTHS + r") (\d{4}),? )?one in every ([\d,]+) (?:housing units|properties) had a foreclosure filing(?: in (" + MONTHS + r") (\d{4}))?", s)
            if m:
                mo, yr = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(5))
                if mo:
                    d = pd.Timestamp(int(yr), MNUM[mo], 1)
                    mon.append(("attom_housing_units_per_foreclosure_filing", d, num(m.group(3)), "housing units per filing (1 in N)", "United States", u))
                    quotes.append(("United States", d.strftime("%Y-%m"), "foreclosure rate 1 in N housing units (month)", m.group(3), "housing units per filing", s, u))
            if not is_ye and "California" in s and rep_month is not None:
                for kind, pat, ser, units in (("foreclosure starts (month)", r"California \(([\d,]+) foreclosure starts\)", "attom_foreclosure_starts", "properties"),
                                              ("REOs (month)", r"California \(([\d,]+) REOs\)", "attom_reo_completed_foreclosures", "properties")):
                    m = re.search(pat, s)
                    if m and re.search(r"greatest number|led the nation|highest number|followed by|included", s):
                        d = rep_month
                        mon.append((ser, d, num(m.group(1)), units, "California", u))
                        quotes.append(("California", d.strftime("%Y-%m"), kind, m.group(1), units, s, u))
            if re.search(r"(first half|first six months) of (\d{4})", s) and re.search(r"[\d,]{6,} U\.S\. properties", s):
                yr = re.search(r"(first half|first six months) of (\d{4})", s).group(2)
                quotes.append(("United States", f"{yr}H1", "mid-year headline", "", "", s, u))

    # distressed sales share (ATTOM Year-End 2016 U.S. Home Sales Report; latest such annual share found on site)
    hs_url = "https://www.attomdata.com/news/most-recent/2016-year-end-home-sales-report/"
    hp = lib.fetch(hs_url, RAWD / "home_sales" / "2016-year-end-home-sales-report.html")
    if hp is not None:
        for s in sentences(article_text(hp)):
            m = re.search(r"shows ([\d.]+) percent of single family home and condo sales in 2016 were distressed sales", s)
            if m:
                quotes.append(("United States", "2016", "distressed sales share of all SFH+condo sales (annual)", m.group(1), "percent", s, hs_url))
            m = re.search(r"down from ([\d.]+) percent of all sales in 2015", s)
            if m and "distressed" in s:
                quotes.append(("United States", "2015", "distressed sales share of all SFH+condo sales (annual)", m.group(1), "percent", s, hs_url))

    # quoted figures (verbatim sentences)
    qrows = [dict(source="ATTOM", url=u, geography=g, period=per, metric=met, value=v, units=un, verbatim_quote=s)
             for g, per, met, v, un, s, u in quotes]
    for y, (cnt, rate) in CHART_LABELS.items():
        qrows.append(dict(source="ATTOM", url=CHART_URL, geography="United States", period=str(y),
                          metric="properties with foreclosure filings / foreclosure rate (chart data labels)",
                          value=f"{cnt};{rate}", units="properties;percent of housing units",
                          verbatim_quote=f"Chart 'U.S. Historical Foreclosure Activity and Rates' data labels for {y}: {cnt:,} ; {rate:.2f}% (image in {YE2025})"))
    qdf = pd.DataFrame(qrows).drop_duplicates(["url", "verbatim_quote", "metric", "period"])
    lib.write_quoted("attom", qdf.to_dict("records"))

    # annual tidy: chart labels (primary) + year-end text values (other series)
    rows = []
    for y, (cnt, rate) in CHART_LABELS.items():
        rows.append(dict(date=pd.Timestamp(y, 1, 1), series="attom_properties_with_foreclosure_filings", value=cnt, units="properties"))
        rows.append(dict(date=pd.Timestamp(y, 1, 1), series="attom_foreclosure_rate_pct_housing_units", value=rate, units="percent of housing units"))
    text_ann = pd.DataFrame(ann, columns=["series", "year", "value", "units", "url"])
    # cross-check chart vs text
    chk = []
    for _, r in text_ann.iterrows():
        if r.series in ("attom_properties_with_foreclosure_filings", "attom_foreclosure_rate_pct_housing_units") and r.year in CHART_LABELS:
            cv = CHART_LABELS[r.year][0 if r.series.endswith("filings") else 1]
            chk.append((r.series, r.year, r.value, cv, r.url))
        elif r.series not in ("attom_properties_with_foreclosure_filings", "attom_foreclosure_rate_pct_housing_units"):
            rows.append(dict(date=pd.Timestamp(r.year, 1, 1), series=r.series, value=r.value, units=r.units))
    pd.DataFrame(chk, columns=["series", "year", "text_value", "chart_value", "url"]).to_csv(RAWD / "chart_vs_text_check.csv", index=False)
    a = pd.DataFrame(rows).drop_duplicates(["date", "series"], keep="last")
    a["freq"] = "A"; a["geo_level"] = "nation"; a["geo"] = "United States"; a["source"] = "ATTOM"; a["sa"] = "NSA"
    a = lib.write_tidy(a, "c_attom_annual")
    m = pd.DataFrame(mon, columns=["series", "date", "value", "units", "geo", "url"]).drop_duplicates(["series", "date", "geo"], keep="last")
    m["freq"] = "M"; m["geo_level"] = m.geo.map(lambda g: "nation" if g == "United States" else "state")
    m["source"] = "ATTOM"; m["sa"] = "NSA"
    m = lib.write_tidy(m, "c_attom_monthly")
    print(len(urls), "report urls;", len(qdf), "quotes")
    print(a.groupby("series").date.agg(["min", "max", "size"]))
    print(m.groupby(["series", "geo"]).date.agg(["min", "max", "size"]))


if __name__ == "__main__":
    main()
