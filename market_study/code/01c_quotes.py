"""01c_quotes.py -- verbatim quoted figures from press releases on allowlisted hosts
(C.A.R. latest release, NAR latest EHS/RCI release, Cotality equity + loan performance releases).

Every quote is located programmatically in the downloaded raw page/PDF: the script finds the
sentence that matches the pattern, takes the value from the regex group, and writes the full
sentence verbatim. A pattern that is not found is reported (and listed in gaps_c.md), never typed in.
Outputs: data/raw/{car,nar,cotality}/quoted_figures.csv (ATTOM quotes are written by 01c_attom.py).
Run: python3 -I code/01c_quotes.py [--refresh]
"""
import importlib.util, pathlib, re, subprocess, html as htmlmod
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
RAW = lib.RAW

CAR_OCT = "https://www.car.org/news-events/mediacenter/newsreleases/2026releases/October2026sales"
CAR_HAI = "https://www.car.org/news-events/mediacenter/newsreleases/2026releases/3qtr2026HAI"
NAR_EHS = "https://www.nar.realtor/newsroom/existing-home-sales-decreased-6-2-percent-in-november"
NAR_RCI = "https://www.nar.realtor/sites/default/files/2026-12/2026-11-realtors-confidence-index-12-09-2026.pdf"
NAR_PHS = "https://www.nar.realtor/sites/default/files/2026-11/phs-10-2026-pending-home-sales-11-18-2026.pdf"
COT = "https://www.cotality.com/press-releases/"

# (source_dir, source, url, raw_path, regex (group 1 = value), geography, period, metric, units)
SPECS = [
    # ---- C.A.R. October 2026 (latest release as of 2026-12-16; November data scheduled ~Dec 17) ----
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"Existing, single-family home sales totaled ([\d,]+) in October", "California", "2026-10", "existing SFH sales, SAAR", "units"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"down 12\.7 percent from ([\d,]+) in October 2025", "California", "2025-10", "existing SFH sales, SAAR (year-ago, as revised)", "units"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"October’s statewide median home price was \$([\d,]+)", "California", "2026-10", "median price existing SFH", "USD"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"below the 300,000-unit benchmark for the (\d+)\w+ consecutive month", "California", "2026-10", "consecutive months of sales below 300,000 SAAR", "months"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"Unsold Inventory Index \(UII\) edged up to ([\d.]+) months", "California", "2026-10", "unsold inventory index", "months"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"was ([\d]+) days in October, down from", "California", "2026-10", "median days to sell SFH", "days"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"sales-price-to-list-price ratio\*? was ([\d.]+) percent in October 2026", "California", "2026-10", "sales-price-to-list-price ratio", "percent"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"Southern California experienced the largest decline, with sales falling ([\d.]+) percent from a year earlier", "Southern California (C.A.R. region)", "2026-10", "sales YoY change (negative)", "percent decline"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"followed by Southern California \(([\d.]+) months\)", "Southern California (C.A.R. region)", "2026-10", "unsold inventory index", "months"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"active listings experienced a seasonal pullback and declined 1\.4 percent from September but remained ([\d.]+) percent above October 2025", "California", "2026-10", "active listings YoY change", "percent"),
    ("car", "CAR", CAR_OCT, "car/releases/2026/October2026sales.html", r"30-year fixed mortgage rate \(FRM\) average increased to ([\d.]+) percent in October", "United States", "2026-10", "30-yr FRM monthly average (C.A.R. from Freddie Mac)", "percent"),
    ("car", "CAR", CAR_HAI, "car/releases/2026/3qtr2026HAI.html", r"(Nineteen) percent of the state’s households could afford", "California", "2026Q3", "Housing Affordability Index (SFH)", "percent of households"),
    ("car", "CAR", CAR_HAI, "car/releases/2026/3qtr2026HAI.html", r"minimum qualifying household income needed .{0,80}?remained at \$([\d,]+) in the third quarter", "California", "2026Q3", "minimum qualifying income (SFH)", "USD"),
    # ---- NAR November 2026 EHS release (Dec 9, 2026) ----
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"seasonally adjusted annual rate of ([\d.]+) million, the lowest since July 2010", "United States", "2026-11", "existing-home sales SAAR (lowest since July 2010)", "million"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"([\d.]+)-month supply of unsold inventory", "United States", "2026-11", "months supply", "months"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"([\d.]+) million units: Total housing inventory", "United States", "2026-11", "total inventory", "million units"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"\$([\d,]+): Median existing-home price", "United States", "2026-11", "median existing-home price", "USD"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"(\d+) days: Median time on market", "United States", "2026-11", "RCI median days on market", "days"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"(\d+)% of sales were first-time homebuyers", "United States", "2026-11", "RCI first-time buyer share", "percent"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"(\d+)% of sales were distressed sales", "United States", "2026-11", "RCI distressed share of sales", "percent"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"when inventory reached (\d+) million homes and more than a third of sales were distressed", "United States", "Great Recession (unspecified peak)", "inventory peak cited by Yun (and >1/3 distressed)", "million homes"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"Housing Affordability Index registered at ([\d.]+)", "United States", "2026-11", "NAR Housing Affordability Index", "index"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"Since 1981, the index has averaged ([\d.]+)", "United States", "1981-2026 average", "NAR Housing Affordability Index long-run average", "index"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"([\d.]+)%: The average 30-year fixed-rate mortgage in November", "United States", "2026-11", "30-yr FRM monthly average (Freddie Mac)", "percent"),
    ("nar", "NAR", NAR_EHS, "nar/newsroom_ehs_nov2026.html", r"West .{0,10}?7\.8% decrease in sales month-over-month to an annual rate of ([\d,]+)", "West (Census region)", "2026-11", "existing-home sales SAAR", "units"),
    ("nar", "NAR", NAR_PHS, "nar/phs-10-2026-pending-home-sales-11-18-2026.pdf", r"2026\s+Oct p\s+([\d.]+)", "United States", "2026-10", "Pending Home Sales Index SA", "index 2001=100"),
    # ---- Cotality (formerly CoreLogic) ----
    ("cotality", "Cotality", COT + "home-equity-q2-2026", "cotality/pages/home-equity-q2-2026.html", r"Only ([\d.]+)% of mortgages are underwater", "United States", "2026Q2", "negative equity share of mortgaged properties", "percent"),
    ("cotality", "Cotality", COT + "us-homeowner-equity-plateau-q2-2026", "cotality/pages/us-homeowner-equity-plateau-q2-2026.html", r"only ([\d.]+)% of all mortgaged properties \(approximately [\d.]+ million homes\) remain in a negative equity position", "United States", "2026Q1", "negative equity share of mortgaged properties", "percent"),
    ("cotality", "Cotality", COT + "us-homeowner-equity-plateau-q2-2026", "cotality/pages/us-homeowner-equity-plateau-q2-2026.html", r"negative equity peaked at a staggering (\d+)% of mortgaged properties in Q4 2009", "United States", "2009Q4 (peak)", "negative equity share of mortgaged properties (peak)", "percent"),
    ("cotality", "Cotality", COT + "home-equity-decreases-nationally-to-end-2025", "cotality/pages/home-equity-decreases-nationally-to-end-2025.html", r"Negative equity increased by 15% to [\d.]+ million homes or ([\d.]+)% of all mortgaged properties year-over-year", "United States", "2025Q4", "negative equity share of mortgaged properties", "percent"),
    ("cotality", "Cotality", COT + "u-s-home-equity-dips-fall-2025", "cotality/pages/u-s-home-equity-dips-fall-2025.html", r"In the current quarter, ([\d.]+)% of homeowners have negative equity", "United States", "2025Q3", "negative equity share of mortgaged properties", "percent"),
    ("cotality", "Cotality", COT + "home-equity-growth-stalls-q2-2025", "cotality/pages/home-equity-growth-stalls-q2-2025.html", r"Q2 2024 historic low of ([\d.]+)%", "United States", "2024Q2 (historic low)", "negative equity share of mortgaged properties (low)", "percent"),
    ("cotality", "Cotality", COT + "beneath-a-resilient-housing-market-borrower-stress-spreads", "cotality/pages/beneath-a-resilient-housing-market-borrower-stress-spreads.html", r"In September 2026, the share of mortgages in some stage of delinquency .{0,80}?was ([\d.]+)%", "United States", "2026-09", "mortgages 30+ days delinquent incl. foreclosure", "percent"),
    ("cotality", "Cotality", COT + "beneath-a-resilient-housing-market-borrower-stress-spreads", "cotality/pages/beneath-a-resilient-housing-market-borrower-stress-spreads.html", r"Serious Delinquency \(90 days or more past due, including loans in foreclosure\): ([\d.]+)%", "United States", "2026-09", "serious delinquency (90+ incl. foreclosure)", "percent"),
    ("cotality", "Cotality", COT + "beneath-a-resilient-housing-market-borrower-stress-spreads", "cotality/pages/beneath-a-resilient-housing-market-borrower-stress-spreads.html", r"foreclosure inventory rate, .{0,80}?held steady at ([\d.]+)%", "United States", "2026-09", "foreclosure inventory rate", "percent"),
    ("cotality", "Cotality", COT + "beneath-a-resilient-housing-market-borrower-stress-spreads", "cotality/pages/beneath-a-resilient-housing-market-borrower-stress-spreads.html", r"downward trend from a high of ([\d.]+)% in August 2020", "United States", "2020-08 (recent high)", "serious delinquency (90+ incl. foreclosure)", "percent"),
]


def text_of(p):
    if p.suffix == ".pdf":
        return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
    t = p.read_text(errors="ignore")
    i = t.find("<main")
    t = t[i:] if i > 0 else t
    t = re.sub(r"<(script|style).*?</\1>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return htmlmod.unescape(t)


def sentence_around(t, m):
    a = max(t.rfind(". ", 0, m.start()), t.rfind("\n", 0, m.start()) if False else -1)
    a = a + 2 if a >= 0 else max(0, m.start() - 200)
    b = t.find(". ", m.end())
    b = b + 1 if b > 0 else m.end() + 200
    if b - a > 400:  # bullet lists without full stops: keep a window around the match
        a, b = max(a, m.start() - 160), min(b, m.end() + 160)
    return re.sub(r"\s+", " ", t[a:b]).strip()


WORDS = {"Nineteen": "19", "Twenty": "20", "Eighteen": "18"}


# Distress figures seen only through web-search summaries (MBA blocked by Cloudflare; DataQuick/Calculated Risk
# hosts not allowlisted). UNVERIFIED leads for the lead analyst; not data.
DISTRESS_LEADS = [
    ("MBA NDS", "https://www.noradarealestate.com/?p=86850", "United States", "2026Q3", "total delinquency rate, SA (1-4 unit)", "4.42", "percent",
     "Search summary of a secondary article: 'The overall seasonally adjusted delinquency rate was 4.42% ... up 5 basis points from the second quarter and 43 basis points from a year earlier.' Report dated Nov 19, 2026 (per summary)."),
    ("MBA NDS", "https://www.noradarealestate.com/?p=86850", "United States", "2026Q3", "seriously delinquent rate, NSA", "2.12", "percent", "Search summary of a secondary article (as above)."),
    ("MBA NDS", "https://www.mba.org/news-and-research/newsroom/news/2025/11/14/mortgage-delinquencies-increase-in-the-third-quarter-of-2025", "United States", "2025Q3", "foreclosure inventory, % of loans", "0.50", "percent", "Search summary: Q3 2025 foreclosure inventory 0.50%, up 2 bp from Q2 2025 (Q3 2026 value not found)."),
    ("MBA NDS", "https://www.mba.org/news-and-research/newsroom/news/2026/02/12/mortgage-delinquencies-increase-in-the-fourth-quarter-of-2025", "United States", "2025Q4", "foreclosure starts, % of loans", "0.20", "percent", "Search summary: 'the share of loans on which foreclosure actions were started remained unchanged at 0.20 percent'."),
    ("DataQuick (via Calculated Risk)", "https://www.calculatedriskblog.com/2009/02/dataquick-california-sales-increase.html", "Southern California (DataQuick 6-county)", "2009-02", "foreclosure resales, % of resales", "56.7", "percent",
     "Search summary: 'Regionwide, foreclosure resales accounted for 56.4 percent of February's resales activity' (first report), later revised; 'peak of 56.7 percent in February'."),
    ("DataQuick (via Calculated Risk)", "https://www.calculatedriskblog.com/search/label/DataQuick", "California", "2009Q1", "foreclosure resales, % of resales", "58.1", "percent",
     "Search summary: 'Foreclosure resales accounted for 58.1% of all California resale activity in the quarter, up from 33.1% last year.'"),
]


def main():
    out, missing = {}, []
    for sd, src, url, rel, pat, geo, per, met, units in SPECS:
        p = RAW / rel
        if not p.exists():
            got = lib.fetch(url, p)
            if got is None:
                missing.append((src, url, met, "download failed")); continue
        t = re.sub(r"[ \t]+", " ", text_of(p))
        t1 = re.sub(r"\s+", " ", t)
        m = re.search(pat, t1)
        if not m:
            missing.append((src, url, met, "pattern not found")); continue
        out.setdefault(sd, []).append(dict(source=src, url=url, geography=geo, period=per, metric=met,
                                           value=WORDS.get(m.group(1), m.group(1).replace(",", "").rstrip(".")), units=units,
                                           verbatim_quote=sentence_around(t1, m)))
    for sd, rows in out.items():
        lib.write_quoted(sd, rows)
        print(sd, len(rows))
    pd.DataFrame(missing, columns=["source", "url", "metric", "why"]).to_csv(RAW / "_logs" / "c_quotes_missing.csv", index=False)
    print("missing:", missing)
    pd.DataFrame([dict(status="UNVERIFIED web-search summary; host blocked; do not use as data", source=a, url=b, geography=c,
                       period=d, metric=e, value=f, units=g, note=h) for a, b, c, d, e, f, g, h in DISTRESS_LEADS]
                 ).to_csv(lib.CLEAN / "c_distress_search_leads_UNVERIFIED.csv", index=False)


if __name__ == "__main__":
    main()
