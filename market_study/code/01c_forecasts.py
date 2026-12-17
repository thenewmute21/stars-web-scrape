"""01c_forecasts.py -- consensus forecasts for 2027 (and 2028 where given).

Primary documents retrieved from allowlisted hosts and parsed programmatically (verbatim sentence kept):
  * Federal Reserve SEP, Dec 9 2026 FOMC (www.federalreserve.gov fomcprojtabl20261209.htm)
  * Redfin 2027 predictions (www.redfin.com, Dec 3 2026)
  * NAR 2027 outlook (www.nar.realtor newsroom release Dec 16 2026 + 2027 Housing Hot Spots report PDF)
  * C.A.R. 2027 California Housing Market Forecast (www.car.org release Oct 7 2026)
  * Zillow Home Value Forecast data file (files.zillowstatic.com ZHVF metro CSV, base 2026-11-30)
Output: data/clean/c_consensus_forecasts.csv/.parquet
  columns: org, publish_date, url, metric, period, value, units, geography, verbatim_quote
Forecasts that could only be seen through web-search summaries (Fannie Mae ESR, MBA, Realtor.com, Zillow's
annual sales outlook, UCLA Anderson) are NOT in that file: hosts are blocked (Cloudflare/PerimeterX or not
allowlisted). They are written to data/clean/c_consensus_forecasts_search_leads_UNVERIFIED.csv for the lead
to verify. Never use those as data without checking the primary document.
Run: python3 -I code/01c_forecasts.py [--refresh]
"""
import importlib.util, io, pathlib, re, subprocess, html as htmlmod
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
RAW = lib.RAW
FD = RAW / "forecasts"
COLS = ["org", "publish_date", "url", "metric", "period", "value", "units", "geography", "verbatim_quote"]

FED_URL = "https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm"
REDFIN_URL = "https://www.redfin.com/news/housing-market-predictions-2027/"
NAR_URL = "https://www.nar.realtor/newsroom/national-association-of-realtors-reveals-10-top-housing-hot-spots-for-2027"
NAR_PDF = "https://www.nar.realtor/sites/default/files/2026-12/2027-housing-hot-spots-the-markets-poised-for-new-buyer-opportunities-report-12-19-2026.pdf"
CAR_URL = "https://www.car.org/news-events/mediacenter/newsreleases/2026releases/2027housingforecast"
ZHVF_URL = "https://files.zillowstatic.com/research/public_csvs/zhvf_growth/Metro_zhvf_growth_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"


def html_text(p):
    t = p.read_text(errors="ignore")
    t = re.sub(r"<(script|style).*?</\1>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", htmlmod.unescape(t))


def sent(t, m):
    a = t.rfind(". ", 0, m.start()); a = a + 2 if a >= 0 else 0
    b = t.find(". ", m.end()); b = b + 1 if b > 0 else len(t)
    if b - a > 400:
        a, b = max(a, m.start() - 160), min(b, m.end() + 160)
    return t[a:b].strip()


def grab(rows, t, pat, org, date, url, metric, period, units, geo, conv=None):
    m = re.search(pat, t)
    if not m:
        print("NOT FOUND:", org, metric, pat); return
    v = m.group(1).replace(",", "")
    rows.append(dict(org=org, publish_date=date, url=url, metric=metric, period=period,
                     value=conv(v) if conv else float(v), units=units, geography=geo, verbatim_quote=sent(t, m)))


def fed(rows):
    p = lib.fetch(FED_URL, RAW / "fed" / "fomcprojtabl20261209.htm")
    t = pd.read_html(io.StringIO(p.read_text(errors="ignore")))[0]
    t.columns = [" | ".join(map(str, c)) for c in t.columns]
    var = t.columns[0]
    med = [c for c in t.columns if c.startswith("Median")]
    keep = {"Change in real GDP": ("real GDP growth, Q4/Q4", "percent"), "Unemployment rate": ("unemployment rate, Q4 average", "percent"),
            "PCE inflation": ("PCE inflation, Q4/Q4", "percent"), "Core PCE inflation4": ("core PCE inflation, Q4/Q4", "percent"),
            "Core PCE inflation": ("core PCE inflation, Q4/Q4", "percent"),
            "Federal funds rate": ("federal funds rate, year-end midpoint (median)", "percent")}
    for _, r in t.iterrows():
        name = str(r[var]).strip()
        name_k = re.sub(r"\d+$", "", name)
        if name_k not in keep and name not in keep:
            continue
        metric, units = keep.get(name, keep.get(name_k))
        for c in med:
            per = c.split(" | ")[1]
            try:
                v = float(str(r[c]).replace("–", "-"))
            except ValueError:
                continue
            rows.append(dict(org="Federal Reserve (FOMC SEP)", publish_date="2026-12-09", url=FED_URL, metric=metric,
                             period=per, value=v, units=units, geography="United States",
                             verbatim_quote=f"SEP Table 1 row '{name}', column 'Median {per}': {r[c]}"))


def redfin(rows):
    p = lib.fetch(REDFIN_URL, FD / "redfin_housing_market_predictions_2027.html")
    t = html_text(p); d = "2026-12-03"
    grab(rows, t, r"expect the 30-year fixed mortgage rate to average ([\d.]+)% in 2027", "Redfin", d, REDFIN_URL, "30-yr fixed mortgage rate, annual average", "2027", "percent", "United States")
    grab(rows, t, r"existing-home sales to total ([\d.]+) million nationwide in 2027", "Redfin", d, REDFIN_URL, "existing-home sales, annual total", "2027", "million", "United States")
    grab(rows, t, r"nationwide in 2027, a ([\d.]+)% uptick from 2026", "Redfin", d, REDFIN_URL, "existing-home sales, % change vs prior year", "2027", "percent", "United States")
    grab(rows, t, r"2027’s median U\.S\. home-sale price to come in (unchanged) from the year before", "Redfin", d, REDFIN_URL,
         "median home-sale price, % change vs prior year", "2027", "percent", "United States", conv=lambda v: 0.0)


def nar(rows):
    p = lib.fetch(NAR_URL, FD / "pages" / "nar_hot_spots_2027.html")
    t = html_text(p); d = "2026-12-16"
    grab(rows, t, r"2027 outlook that projects existing-home sales and prices remaining (flat)", "NAR", d, NAR_URL,
         "existing-home sales, % change vs prior year", "2027", "percent", "United States", conv=lambda v: 0.0)
    grab(rows, t, r"2027 outlook that projects existing-home sales and prices remaining (flat)", "NAR", d, NAR_URL,
         "median existing-home price, % change vs prior year", "2027", "percent", "United States", conv=lambda v: 0.0)
    grab(rows, t, r"mortgage rates averaging ([\d.]+) percent", "NAR", d, NAR_URL, "30-yr fixed mortgage rate, annual average", "2027", "percent", "United States")
    pp = lib.fetch(NAR_PDF, FD / "nar_2027_housing_hot_spots_report.pdf")
    if pp is not None:
        pt = subprocess.run(["pdftotext", str(pp), "-"], capture_output=True, text=True).stdout
        pt = re.sub(r"\s+", " ", pt)
        grab(rows, pt, r"NAR expects existing-home sales to remain (unchanged) from 2026", "NAR", d, NAR_PDF,
             "existing-home sales, % change vs prior year", "2027", "percent", "United States", conv=lambda v: 0.0)


def car(rows):
    p = lib.fetch(CAR_URL, RAW / "car" / "releases" / "2026" / "2027housingforecast.html")
    t = html_text(p); d = "2026-10-07"; g = "California"
    grab(rows, t, r"sales are forecast to total ([\d,]+) units in 2027", "C.A.R.", d, CAR_URL, "existing SFH sales, annual total", "2027", "units", g)
    grab(rows, t, r"units in 2027, an increase of ([\d.]+) percent from 2026", "C.A.R.", d, CAR_URL, "existing SFH sales, % change vs prior year", "2027", "percent", g)
    grab(rows, t, r"median home price is forecast to rise ([\d.]+) percent to \$[\d,]+ in 2027", "C.A.R.", d, CAR_URL, "median SFH price, % change vs prior year", "2027", "percent", g)
    grab(rows, t, r"median home price is forecast to rise [\d.]+ percent to \$([\d,]+) in 2027", "C.A.R.", d, CAR_URL, "median SFH price", "2027", "USD", g)
    grab(rows, t, r"average 30-year, fixed mortgage interest rate will remain at ([\d.]+)% in 2027", "C.A.R.", d, CAR_URL, "30-yr fixed mortgage rate, annual average", "2027", "percent", "United States")
    grab(rows, t, r"Housing affordability\*? is expected to remain unchanged at (\d+) percent next year", "C.A.R.", d, CAR_URL, "Housing Affordability Index (SFH)", "2027", "percent of households", g)
    grab(rows, t, r"California’s unemployment rate is expected to dip to ([\d.]+) percent in 2027", "C.A.R.", d, CAR_URL, "unemployment rate, annual average", "2027", "percent", g)
    grab(rows, t, r"projected 2026 annual sales figure of ([\d,]+)", "C.A.R.", d, CAR_URL, "existing SFH sales, annual total (projected)", "2026", "units", g)


def zillow(rows):
    p = lib.fetch(ZHVF_URL, FD / "zillow_Metro_zhvf_growth_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv")
    z = pd.read_csv(p)
    base = z["BaseDate"].iloc[0]
    hcols = [c for c in z.columns if re.match(r"\d{4}-\d{2}-\d{2}", c)]
    focus = ["United States", "Los Angeles, CA", "Riverside, CA", "San Diego, CA", "Oxnard, CA"]
    for _, r in z[z.RegionName.isin(focus)].iterrows():
        for c in hcols:
            rows.append(dict(org="Zillow (ZHVF data file)", publish_date=str(base), url=ZHVF_URL,
                             metric="Zillow Home Value Index (typical home value), forecast % change from base month",
                             period=f"{base} to {c}", value=float(r[c]), units="percent",
                             geography=("United States" if r.RegionName == "United States" else f"{r.RegionName} (Zillow metro)"),
                             verbatim_quote=f"CSV row RegionName='{r.RegionName}', BaseDate={base}, column {c}: {r[c]}"))


# Search-engine summaries only (hosts blocked). Kept separate, flagged UNVERIFIED; not data.
LEADS = [
    ("Fannie Mae ESR", "2026-12-09 (per search summary)", "https://www.skybriz.com/market-updates/fannie-mae-cut-its-2027-existing-home-sales-forecast-by-134-000/", "existing-home sales, annual total", "2027", "3.855", "million", "United States",
     "Search summary: 'Fannie Mae cut its 2027 forecast to 3.855 million, down from 3.989 million in November ... announced on Dec. 9.'"),
    ("Fannie Mae ESR", "2026-12-09 (per search summary)", "https://therealdeal.com/national/2026/12/16/here-are-key-takeaways-from-nars-2027-forecast/", "30-yr fixed mortgage rate, annual average", "2027", "7.2", "percent", "United States",
     "Search summary citing secondary coverage: 'Fannie Mae's December 9 forecast projects average mortgage rates of 7.2% in 2027 and 7.1% in 2028.' (another search summary said 7.5%; conflicting)"),
    ("Fannie Mae ESR", "2026-12-09 (per search summary)", "https://therealdeal.com/national/2026/12/16/here-are-key-takeaways-from-nars-2027-forecast/", "30-yr fixed mortgage rate, annual average", "2028", "7.1", "percent", "United States",
     "Search summary (same as above)."),
    ("Fannie Mae ESR", "2026-11 (per search summary)", "https://nowbam.com/2027-forecast-comparison-what-10-housing-forecasts-say-about-next-year/", "home price (Fannie Mae HPI) Q4/Q4 change", "2027", "0.6", "percent", "United States",
     "Search summary of November forecast: 'roughly 0.6% growth from Q4 2026 to Q4 2027'."),
    ("MBA", "2026-11-17 (per search summary)", "https://nowbam.com/mortgage-rates-above-7-through-2027-according-to-mbas-latest-forecast/", "existing-home sales, annual total", "2027", "3.99", "million", "United States",
     "Search summary: 'MBA projects about 3.99 million in 2027, down from 4.019 million in 2026, before a rise to about 4.097 million in 2028.'"),
    ("MBA", "2026-11-17 (per search summary)", "https://nowbam.com/mortgage-rates-above-7-through-2027-according-to-mbas-latest-forecast/", "existing-home sales, annual total", "2028", "4.097", "million", "United States", "Search summary (same as above)."),
    ("MBA", "2026-11-17 (per search summary)", "https://nowbam.com/mortgage-rates-above-7-through-2027-according-to-mbas-latest-forecast/", "30-yr fixed mortgage rate, Q4", "2027Q4", "7.1", "percent", "United States",
     "Search summary: 'MBA's 30-year fixed forecast runs about 7.2% through 2027 and eases to 7.1% by Q4 2027.'"),
    ("MBA", "2026-11-17 (per search summary)", "https://nowbam.com/mortgage-rates-above-7-through-2027-according-to-mbas-latest-forecast/", "housing starts, % change", "2027", "-6", "percent (approx.)", "United States",
     "Search summary: 'housing starts are projected to drop about 6% in 2027'; median existing price 'from about $418,000 to about $410,000'."),
    ("Realtor.com", "2026-12-02 (per search summary)", "https://www.mannpublications.com/mannreport/2026/12/02/realtor-com-2027-housing-forecast-market-balance-will-tilt-toward-buyers-but-affordability-expected-to-lag/", "existing-home sales, annual total", "2027", "3.89", "million", "United States",
     "Search summary: 'Existing-home sales are projected to decline 2.9% in 2027 to 3.89 million, down from an expected 4.00 million in 2026.'"),
    ("Realtor.com", "2026-12-02 (per search summary)", "https://www.mannpublications.com/mannreport/2026/12/02/realtor-com-2027-housing-forecast-market-balance-will-tilt-toward-buyers-but-affordability-expected-to-lag/", "median existing-home price, % change", "2027", "1.2", "percent", "United States",
     "Search summary: 'Home sales prices are set to increase by 1.2% in 2027, rising to $423,000 nationally.'"),
    ("Realtor.com", "2026-12-02 (per search summary)", "https://www.mannpublications.com/mannreport/2026/12/02/realtor-com-2027-housing-forecast-market-balance-will-tilt-toward-buyers-but-affordability-expected-to-lag/", "30-yr fixed mortgage rate, annual average", "2027", "6.9", "percent", "United States",
     "Search summary: 'Realtor.com forecasts that the average 30-year fixed mortgage rate will be 6.9% in 2027, up from an expected 6.6% average in 2026.'"),
    ("Realtor.com", "2026-12-02 (per search summary)", "https://www.mannpublications.com/mannreport/2026/12/02/realtor-com-2027-housing-forecast-market-balance-will-tilt-toward-buyers-but-affordability-expected-to-lag/", "existing-home inventory, avg % change", "2027", "5.0", "percent", "United States",
     "Search summary: 'Realtor.com forecasts existing-home inventory will rise 5.0% on average in 2027.'"),
    ("Zillow (annual outlook)", "2026-12-03 (per search summary)", "https://s25.q4cdn.com/975009107/files/doc_news/Zillow-predicts-2027-will-be-the-slowest-year-for-home-sales-since-the-housing-bust-2026.pdf", "existing-home sales, annual total", "2027", "3.5", "million (approx.)", "United States",
     "Search summary: 'Zillow expects existing-home sales to decline 5.4 percent in 2027 to about 3.5 million ... the lowest annual total since 2011.'"),
    ("Zillow (annual outlook)", "2026-12-03 (per search summary)", "https://s25.q4cdn.com/975009107/files/doc_news/Zillow-predicts-2027-will-be-the-slowest-year-for-home-sales-since-the-housing-bust-2026.pdf", "home values, % change", "2027", "1.3", "percent", "United States",
     "Search summary: 'Home values, meanwhile, are forecast to increase 1.3 percent nationally.' (differs from ZHVF CSV +0.5% Nov-26 to Nov-27; different window)"),
    ("UCLA Anderson Forecast", "2026-12 (per search summary)", "https://newsroom.ucla.edu/releases/ucla-anderson-forecast-december-2026", "California unemployment rate, annual average", "2027", "4.9", "percent", "California",
     "Search summary of the SEPTEMBER 2026 outlook (December housing figures not found): 'California's unemployment rate to average 5.2% in 2026, 4.9% in 2027 and 4.4% in 2028.'"),
]


def main():
    rows = []
    fed(rows); redfin(rows); nar(rows); car(rows); zillow(rows)
    df = pd.DataFrame(rows)[COLS].dropna(subset=["value"])
    lib.CLEAN.mkdir(parents=True, exist_ok=True)
    df.to_csv(lib.CLEAN / "c_consensus_forecasts.csv", index=False)
    df.astype({"value": float}).to_parquet(lib.CLEAN / "c_consensus_forecasts.parquet", index=False)
    leads = pd.DataFrame(LEADS, columns=COLS)
    leads.insert(0, "status", "UNVERIFIED web-search summary; primary host blocked; do not use as data")
    leads.to_csv(lib.CLEAN / "c_consensus_forecasts_search_leads_UNVERIFIED.csv", index=False)
    print(df.groupby("org").size()); print(df[~df.org.str.startswith("Zillow")][["org", "metric", "period", "value"]].to_string())


if __name__ == "__main__":
    main()
