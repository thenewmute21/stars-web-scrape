"""01c_sources_log.py -- builds data/sources_log_c.csv from the prefix-c clean files (coverage computed from data).
Run after the other 01c_* scripts: python3 -I code/01c_sources_log.py
"""
import importlib.util, pathlib
import pandas as pd

spec = importlib.util.spec_from_file_location("lib", pathlib.Path(__file__).with_name("01c_lib.py"))
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
C = lib.CLEAN

FILES = {
    "c_car_monthly": ("CAR", "https://www.car.org/news-events/mediacenter/newsreleases (2025releases, 2026releases: monthly Home Sales and Price Reports)",
                      "data/raw/car/releases/<year>/*sales*.html",
                      "Parsed from county tables in each monthly release (current, prior month, year-ago month); latest release wins on overlaps. Historical xlsx (1990+) on carorg.sharepoint.com blocked; see gaps_c.md."),
    "c_car_hai_quarterly": ("CAR", "https://www.car.org/news-events/mediacenter/newsreleases (quarterly Housing Affordability releases)",
                            "data/raw/car/releases/<year>/*hai*.html", "Traditional HAI table per release (current, prior quarter, year-ago quarter). History since 1984 on SharePoint blocked."),
    "c_nar_monthly": ("NAR", "https://www.nar.realtor/research-and-statistics/housing-statistics/existing-home-sales (+ pending-home-sales, realtors-confidence-index pages)",
                      "data/raw/nar/*.pdf", "Parsed with pdftotext from latest release PDFs only (13 months). Historical file is sold in the REALTOR Store (restricted)."),
    "c_nar_annual": ("NAR", "same PDFs as c_nar_monthly", "data/raw/nar/*.pdf", "Annual rows printed at the top of each PDF (3 years)."),
    "c_nar_metro_quarterly": ("NAR", "https://www.nar.realtor/research-and-statistics/housing-statistics/metropolitan-median-area-prices-and-affordability",
                              "data/raw/nar/metro-home-prices-q3-2026-single-family-2026-10-29.pdf", "SoCal metros + US only; NAR prints values in $000s (converted to USD)."),
    "c_attom_annual": ("ATTOM", "https://www.attomdata.com/news/market-trends/foreclosures/2025-year-end-foreclosure-market-report/ (+ year-end reports 2016-2025)",
                       "data/raw/attom/us_historical_foreclosure_activity_2005_2025_chart.png; data/raw/attom/reports/*.html",
                       "Filings and rate 2005-2025 transcribed from the chart's printed data labels; cross-checked equal to year-end report text for 2016-2025 (data/raw/attom/chart_vs_text_check.csv). Starts/REO from report text (2016-2025) plus peaks quoted (2009 starts, 2010 REO)."),
    "c_attom_monthly": ("ATTOM", "https://www.attomdata.com/news/category/foreclosures/ (monthly U.S. Foreclosure Market Reports)",
                        "data/raw/attom/reports/*.html", "Headline sentences; California only when named among top states (irregular). Latest report published: August 2026 (released 2026-09-17)."),
}


def main():
    rows = []
    for f, (src, url, raw, note) in FILES.items():
        d = pd.read_parquet(C / f"{f}.parquet")
        for (ser, units, sa, freq), g in d.groupby(["series", "units", "sa", "freq"]):
            rows.append(dict(source=src, series_id=ser, description=f"{ser} ({f})", url_or_endpoint=url, pull_date_utc=lib.VINTAGE,
                             frequency=freq, units=units, sa=sa, geography="; ".join(sorted(g.geo.unique()))[:300] + (" ..." if g.geo.nunique() > 8 else ""),
                             coverage_start=g.date.min().date(), coverage_end=g.date.max().date(), raw_file=raw, notes=note))
    fc = pd.read_csv(C / "c_consensus_forecasts.csv")
    for org, g in fc.groupby("org"):
        rows.append(dict(source=org, series_id="c_consensus_forecasts", description=f"{org} forecasts: " + "; ".join(sorted(g.metric.unique()))[:250],
                         url_or_endpoint="; ".join(sorted(g.url.unique())), pull_date_utc=lib.VINTAGE, frequency="A", units="see file", sa="",
                         geography="; ".join(sorted(g.geography.unique()))[:200], coverage_start=str(g.period.min()), coverage_end=str(g.period.max()),
                         raw_file="data/raw/forecasts/, data/raw/fed/, data/raw/car/releases/2026/2027housingforecast.html", notes="Primary document parsed; verbatim_quote column holds the sentence/cell."))
    for sd in ("car", "nar", "attom", "cotality"):
        q = pd.read_csv(lib.RAW / sd / "quoted_figures.csv")
        rows.append(dict(source=sd.upper(), series_id=f"quoted_figures ({sd})", description=f"{len(q)} verbatim quoted figures: " + "; ".join(sorted(q.metric.unique()))[:250],
                         url_or_endpoint="; ".join(sorted(q.url.unique()))[:400], pull_date_utc=lib.VINTAGE, frequency="point values", units="see file", sa="",
                         geography="; ".join(sorted(q.geography.astype(str).unique()))[:200], coverage_start=str(q.period.astype(str).min()), coverage_end=str(q.period.astype(str).max()),
                         raw_file=f"data/raw/{sd}/quoted_figures.csv", notes="Sentences located programmatically in downloaded raw pages."))
    for f, note in (("c_consensus_forecasts_search_leads_UNVERIFIED.csv", "Fannie Mae, MBA, Realtor.com, Zillow annual outlook, UCLA: web-search summaries only (hosts blocked). Not data."),
                    ("c_distress_search_leads_UNVERIFIED.csv", "MBA NDS and DataQuick SoCal figures from web-search summaries only. Not data.")):
        rows.append(dict(source="web search (unverified)", series_id=f, description="UNVERIFIED leads", url_or_endpoint="see file", pull_date_utc=lib.VINTAGE,
                         frequency="", units="", sa="", geography="", coverage_start="", coverage_end="", raw_file=f"data/clean/{f}", notes=note))
    out = pd.DataFrame(rows)
    out.to_csv(lib.ROOT / "data" / "sources_log_c.csv", index=False)
    print(len(out), "rows")


if __name__ == "__main__":
    main()
