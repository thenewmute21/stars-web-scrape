"""Agent a: national macro/housing series (longest history) + California / SoCal official series.

Usage:  python3 -I code/01a_pull_national.py [--refresh] [--skip-fred] [--fred-retries N]

Sources: FRED (fredgraph.csv), Census (NRS, NRC, HVS), FHFA (HPI master, county/ZIP annual HPI, NMDB),
NY Fed (Household Debt & Credit), Freddie Mac PMMS, Federal Reserve Board DDP (H.15, CHGDEL, FOR),
Shiller long-run home prices (shillerdata.com).

Follows code/CONVENTIONS.md: raw bytes saved under data/raw/<source>/, cached unless --refresh,
every request logged to data/raw/_logs/a.log, tidy long output in data/clean/a_*.parquet + .csv.
No values are typed by hand; every value comes from a downloaded file.
"""
from __future__ import annotations

import datetime as dt
import io
import re
import sys
import warnings
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a_fetch as F  # noqa: E402
from a_fred_list import FRED  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = F.ROOT
RAW = F.RAW
CLEAN = ROOT / "data" / "clean"
DATA = ROOT / "data"
VINTAGE = dt.date.today().isoformat()
F.REFRESH = "--refresh" in sys.argv
SKIP_FRED = "--skip-fred" in sys.argv
FRED_RETRIES = int(sys.argv[sys.argv.index("--fred-retries") + 1]) if "--fred-retries" in sys.argv else 2

TIDY = ["date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa", "vintage"]
US, CA = "United States", "California"
SOCAL_COUNTY_FIPS = {"06037": "Los Angeles County, CA", "06059": "Orange County, CA",
                     "06073": "San Diego County, CA", "06065": "Riverside County, CA",
                     "06071": "San Bernardino County, CA", "06111": "Ventura County, CA"}
SOCAL_CBSA = {"31084": "Los Angeles-Long Beach-Glendale, CA (MSAD)", "11244": "Anaheim-Santa Ana-Irvine, CA (MSAD)",
              "41740": "San Diego-Chula Vista-Carlsbad, CA (MSA)", "40140": "Riverside-San Bernardino-Ontario, CA (MSA)",
              "37100": "Oxnard-Thousand Oaks-Ventura, CA (MSA)"}

SOURCES_LOG: list[dict] = []   # one row per series (filled in build_logs)
META: dict[tuple, dict] = {}   # (source, series, geo) -> {description, url, raw_file, notes, freq_native}
GAPS: list[tuple[str, str, str]] = []  # (item, reason, substitute)
pk = lambda b: b[:2] == b"PK"  # noqa: E731  xlsx/zip signature
cfb = lambda b: b[:4] == bytes.fromhex("D0CF11E0") or b[:2] == b"PK"  # noqa: E731  xls or xlsx


def frame(dates, values, *, freq, geo_level, geo, source, series, units, sa, desc="", url="", raw="", notes=""):
    df = pd.DataFrame({"date": pd.to_datetime(dates), "value": pd.to_numeric(values, errors="coerce")})
    df = df.dropna(subset=["date", "value"])
    df["freq"], df["geo_level"], df["geo"], df["source"] = freq, geo_level, geo, source
    df["series"], df["units"], df["sa"], df["vintage"] = series, units, sa, VINTAGE
    META[(source, series, geo, freq)] = dict(description=desc, url=url, raw_file=str(raw).replace(str(ROOT) + "/", ""),
                                             notes=notes, units=units, sa=sa, geo_level=geo_level)
    return df[TIDY]


def num(x):
    """Parse spreadsheet cells like '*65.7', '(NA)', '1,234', 'X' to float or NaN."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    s = re.sub(r"[^0-9.\-]", "", str(x))
    try:
        return float(s) if s not in ("", "-", ".") else float("nan")
    except ValueError:
        return float("nan")


def ymd(year, month):
    return pd.to_datetime(pd.DataFrame({"year": year.astype(int), "month": month.astype(int), "day": 1}))


def month_avg(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly average of a weekly/daily tidy frame -> freq M, series suffix _m."""
    m = df.copy()
    m["date"] = m["date"].dt.to_period("M").dt.to_timestamp()
    keys = [c for c in TIDY if c not in ("date", "value", "freq")]
    out = m.groupby(keys + ["date"], as_index=False)["value"].mean()
    out["freq"] = "M"
    out["series"] = out["series"] + "_m"
    for (src, ser, geo, fq), meta in list(META.items()):
        if ser + "_m" in set(out["series"]) and fq in ("W", "D") and geo in set(out["geo"]):
            META[(src, ser + "_m", geo, "M")] = {**meta, "notes": (meta["notes"] + "; " if meta["notes"] else "")
                                                 + f"monthly average of native {'weekly' if fq == 'W' else 'daily'} observations (computed by 01a)"}
    return out[TIDY]


# --------------------------------------------------------------------------------------------------
# 1. FRED
# --------------------------------------------------------------------------------------------------
FRED_SUBST = {
    "MORTGAGE30US": "a_freddiemac_pmms: pmms_30y_frm (+ _m)", "MORTGAGE15US": "a_freddiemac_pmms: pmms_15y_frm (+ _m)",
    "MORTGAGE5US": "a_freddiemac_pmms: pmms_5_1_arm (to 2022-11)", "FEDFUNDS": "a_fed_board: frb_fed_funds_effective",
    "DGS10": "a_fed_board: frb_treasury_10y (H.15 monthly average)",
    "T10Y2Y": "a_fed_board: frb_treasury_10y and frb_treasury_2y (monthly; spread not computed)",
    "HOUST": "a_census: census_nrc_starts_total_saar", "PERMIT": "a_census: census_nrc_permits_total_saar",
    "HSN1F": "a_census: census_nrs_sold_saar", "MSACSR": "a_census: census_nrs_months_supply_sa",
    "NHSUSSPT": "a_census: census_nrs_for_sale_sa", "NHFSEPUCS": "a_census: census_nrs_for_sale_completed_sa",
    "USSTHPI": "a_fhfa: fhfa_hpi_at (United States)", "HPIPONM226S": "a_fhfa: fhfa_hpi_po_sa (United States, M)",
    "HPIPONM226N": "a_fhfa: fhfa_hpi_po (United States, M)", "MSPUS": "a_census: census_nrs_median_price_q",
    "ASPUS": "a_census: census_nrs_average_price_q", "RHORUSQ156N": "a_census: census_hvs_homeownership_rate",
    "RHVRUSQ156N": "a_census: census_hvs_homeowner_vacancy_rate", "RRVRUSQ156N": "a_census: census_hvs_rental_vacancy_rate",
    "DRSFRMACBS": "a_fed_board: frb_delinq_resid_re_all_banks_sa", "DRSFRMT100S": "a_fed_board: frb_delinq_resid_re_top100_sa",
    "MDSP": "a_fed_board: frb_dsr_mortgage (ends 2024Q1)", "TDSP": "a_fed_board: frb_dsr_total (ends 2024Q1)",
    "CASTHPI": "a_fhfa: fhfa_hpi_at (California)", "ATNHPIUS": "a_fhfa: fhfa_hpi_at (matching SoCal CBSA/MD)",
    "TTLHHM156N": "none (HVS table 13 not parsed)",
    "EXHOSLUS": "none here; NAR publishes directly (www.nar.realtor) - NAR/C.A.R. pull is another agent's scope",
    "HOSINVUS": "none here; NAR direct (another agent's scope)", "HOSMEDUS": "none here; NAR direct (another agent's scope)",
    "HOSSUPUS": "none here; NAR direct (another agent's scope)", "FIXHAI": "none here; NAR HAI direct (another agent's scope)",
    "MEDLISPR": "Realtor.com direct pull (another agent's scope)", "ACTLISCO": "Realtor.com direct pull (another agent's scope)",
    "MEDDAYON": "Realtor.com direct pull (another agent's scope)", "PRIREDCO": "Realtor.com direct pull (another agent's scope)",
    "NEWLISCO": "Realtor.com direct pull (another agent's scope)", "PENLISCO": "Realtor.com direct pull (another agent's scope)",
}


def pull_fred() -> list[pd.DataFrame]:
    ok = lambda b: b[:40].lower().startswith((b"observation_date", b"date"))  # noqa: E731
    out = []
    for sid, geo_level, geo, series, units, sa, desc in FRED:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        dest = RAW / "fred" / f"{sid}.csv"
        if not dest.exists() and not SKIP_FRED:
            F.fetch(url, dest, retries=FRED_RETRIES, use_curl=True, validate=ok)
        if not dest.exists():
            GAPS.append((f"FRED {sid} ({desc}, {geo})",
                         "fredgraph.csv request failed (FRED returned empty replies through the sandbox proxy during pull)",
                         FRED_SUBST.get(sid, FRED_SUBST.get(sid[:8], "none on an allowed host"))))
            continue
        d = pd.read_csv(dest)
        d.columns = ["date", "value"]
        d["date"] = pd.to_datetime(d["date"])
        d["value"] = pd.to_numeric(d["value"].replace(".", None), errors="coerce")
        d = d.dropna()
        if d.empty:
            GAPS.append((f"FRED {sid}", "file downloaded but contains no observations", ""))
            continue
        step = d["date"].diff().dt.days.median()
        fq = "D" if step <= 3 else "W" if step <= 8 else "M" if step <= 65 else "Q" if step <= 95 else "A"  # <=65: bimonthly CPI kept as M
        f = frame(d["date"], d["value"], freq=fq, geo_level=geo_level, geo=geo, source="FRED", series=series,
                  units=units, sa=sa, desc=f"{desc} [FRED {sid}]", url=url, raw=dest,
                  notes="retrieved via the Claude WebFetch tool (sandbox proxy to fred.stlouisfed.org returned empty replies); CSV bytes saved as returned; units/SA per FRED series page")
        if fq == "D":
            out.append(month_avg(f))            # daily kept only as monthly average (conventions allow W/M/Q/A)
        elif fq == "W":
            out += [f, month_avg(f)]
        else:
            out.append(f)
    return out


# --------------------------------------------------------------------------------------------------
# 2. Census: New Residential Sales, New Residential Construction, HVS
# --------------------------------------------------------------------------------------------------
CENSUS_NRS = "https://www.census.gov/construction/nrs/xls/"
CENSUS_NRC = "https://www.census.gov/construction/nrc/xls/"
CENSUS_HVS = "https://www.census.gov/housing/hvs/data/"


def _monthly_rows(path, sheet):
    d = pd.read_excel(path, sheet_name=sheet, header=None)
    d = d[d[0].apply(lambda v: isinstance(v, (dt.datetime, pd.Timestamp)))]
    return d.rename(columns={0: "date"})


def pull_census() -> list[pd.DataFrame]:
    out = []
    files = {}
    for f in ["sold_cust.xlsx", "fsale_cust.xlsx", "stage_cust.xlsx", "price_cust.xlsx", "pricereg_cust.xlsx",
              "newressales.xlsx"]:
        files[f] = F.fetch(CENSUS_NRS + f, RAW / "census" / f"nrs_{f}", validate=pk)
    for f in ["starts_cust.xlsx", "permits_cust.xlsx"]:
        files[f] = F.fetch(CENSUS_NRC + f, RAW / "census" / f"nrc_{f}", validate=pk)
    for f in ["histtab1.xlsx", "histtab2.xlsx", "histtab14.xlsx", "histtab14a.xlsx"]:
        files[f] = F.fetch(CENSUS_HVS + f, RAW / "census" / f"hvs_{f}", validate=pk)

    def add(path, sheet, col, series, units, sa, desc, geo=US, geo_level="nation", notes=""):
        if path is None:
            GAPS.append((f"Census {series}", "download failed", ""))
            return
        d = _monthly_rows(path, sheet)
        url = (CENSUS_NRS if "nrs_" in path.name else CENSUS_NRC) + path.name.split("_", 1)[1]
        out.append(frame(d["date"], d[col].map(num), freq="M", geo_level=geo_level, geo=geo, source="Census",
                         series=series, units=units, sa=sa, desc=desc, url=url, raw=path, notes=notes))

    p = files["sold_cust.xlsx"]
    add(p, "Monthly", 1, "census_nrs_sold", "thousands of units (monthly count)", "NSA", "New single-family houses sold during month")
    add(p, "Monthly", 5, "census_nrs_sold", "thousands of units (monthly count)", "NSA", "New single-family houses sold during month, West region", geo="West Census Region", geo_level="region")
    add(p, "Monthly", 6, "census_nrs_sold_saar", "thousands of units, SAAR", "SA", "New single-family houses sold, seasonally adjusted annual rate (= FRED HSN1F)")
    add(p, "Monthly", 10, "census_nrs_sold_saar", "thousands of units, SAAR", "SA", "New single-family houses sold, SAAR, West region", geo="West Census Region", geo_level="region")
    p = files["fsale_cust.xlsx"]
    add(p, "Monthly", 1, "census_nrs_for_sale", "thousands of units (end of period)", "NSA", "New single-family houses for sale at end of period")
    add(p, "Monthly", 5, "census_nrs_for_sale", "thousands of units (end of period)", "NSA", "New houses for sale, West region", geo="West Census Region", geo_level="region")
    add(p, "Monthly", 6, "census_nrs_months_supply", "months", "NSA", "Months' supply of new houses at current sales rate (NSA)")
    add(p, "Monthly", 7, "census_nrs_for_sale_sa", "thousands of units (end of period)", "SA", "New houses for sale, SA (= FRED NHSUSSPT)")
    add(p, "Monthly", 8, "census_nrs_months_supply_sa", "months", "SA", "Months' supply of new houses, SA (= FRED MSACSR)")
    p = files["stage_cust.xlsx"]
    stage = {1: "sold_total", 2: "sold_not_started", 3: "sold_under_construction", 4: "sold_completed",
             5: "for_sale_total", 6: "for_sale_not_started", 7: "for_sale_under_construction", 8: "for_sale_completed"}
    for c, nm in stage.items():
        if c != 1 and c != 5:
            add(p, "Not Seasonally Adjusted", c, f"census_nrs_{nm}", "thousands of units", "NSA", f"New houses {nm.replace('_', ' ')} (by stage of construction)")
            add(p, "Seasonally Adjusted", c, f"census_nrs_{nm}_sa", "thousands of units" + (", SAAR" if c <= 4 else ""), "SA",
                f"New houses {nm.replace('_', ' ')} (by stage of construction), SA" + (" (= FRED NHFSEPUCS)" if c == 8 else ""))
    add(p, "Not Seasonally Adjusted", 9, "census_nrs_median_months_for_sale", "months", "NSA",
        "Median number of months for sale since completion (new houses sold during period)")
    p = files["price_cust.xlsx"]
    add(p, "Monthly", 1, "census_nrs_median_price", "dollars", "NSA", "Median sales price of new houses sold")
    add(p, "Monthly", 2, "census_nrs_average_price", "dollars", "NSA", "Average sales price of new houses sold")
    p = files["pricereg_cust.xlsx"]
    if p:
        d = pd.read_excel(p, sheet_name="Q6-Price Qtr", header=None)
        d = d[d[0].astype(str).str.fullmatch(r"\d{4}Q[1-4]")]
        dates = pd.PeriodIndex(d[0].astype(str), freq="Q").to_timestamp()
        for c, nm, geo, gl in [(1, "census_nrs_median_price_q", US, "nation"), (5, "census_nrs_median_price_q", "West Census Region", "region"),
                               (6, "census_nrs_average_price_q", US, "nation"), (10, "census_nrs_average_price_q", "West Census Region", "region")]:
            out.append(frame(dates, d[c].map(num), freq="Q", geo_level=gl, geo=geo, source="Census", series=nm,
                             units="dollars", sa="NSA", desc=f"{'Median' if 'median' in nm else 'Average'} sales price of new houses sold, quarterly (Table Q6; = FRED {'MSPUS' if 'median' in nm else 'ASPUS'} for US)",
                             url=CENSUS_NRS + "pricereg_cust.xlsx", raw=p))
    for key, nm in [("starts_cust.xlsx", "starts"), ("permits_cust.xlsx", "permits")]:
        p = files[key]
        lbl = "Housing units started" if nm == "starts" else "Housing units authorized by building permits"
        add(p, "Seasonally Adjusted", 1, f"census_nrc_{nm}_total_saar", "thousands of units, SAAR", "SA", f"{lbl}, total (= FRED {'HOUST' if nm == 'starts' else 'PERMIT'})")
        add(p, "Seasonally Adjusted", 2, f"census_nrc_{nm}_1unit_saar", "thousands of units, SAAR", "SA", f"{lbl}, 1 unit")
        add(p, "Not Seasonally Adjusted", 1, f"census_nrc_{nm}_total", "thousands of units (monthly)", "NSA", f"{lbl}, total")
        add(p, "Not Seasonally Adjusted", 2, f"census_nrc_{nm}_1unit", "thousands of units (monthly)", "NSA", f"{lbl}, 1 unit")
        add(p, "Seasonally Adjusted", 11, f"census_nrc_{nm}_total_saar", "thousands of units, SAAR", "SA", f"{lbl}, total, West region", geo="West Census Region", geo_level="region")

    # HVS quarterly tables
    def hvs_by_quarter_rows(path, colmap, series, units, desc, sa="NSA"):
        d = pd.read_excel(path, header=None)
        yr, rows = None, []
        for _, r in d.iterrows():
            lab = str(r[0]).strip()
            if re.fullmatch(r"\d{4}\d?r?\d?", lab) and pd.isna(r[1]):
                yr = int(lab[:4])
                continue
            m = re.match(r"(1st|2nd|3rd|4th)", lab)
            if yr and m:
                q = {"1st": 1, "2nd": 2, "3rd": 3, "4th": 4}[m.group(1)]
                for c, geo in colmap.items():
                    rows.append((pd.Timestamp(yr, 3 * q - 2, 1), geo, num(r[c])))
            if lab.startswith("Source"):
                break
        t = pd.DataFrame(rows, columns=["date", "geo", "value"])
        for geo, g in t.groupby("geo"):
            out.append(frame(g["date"], g["value"], freq="Q", geo_level="nation" if geo == US else "region", geo=geo,
                             source="Census", series=series, units=units, sa=sa, desc=desc,
                             url=CENSUS_HVS + path.name[4:], raw=path,
                             notes="CPS/HVS; 2025Q4 based on Nov-Dec 2025 only (Oct 2025 not collected, funding lapse)"))

    def hvs_by_year_rows(path, series, units, desc, sa):
        """Tables 14/14a: a year row followed by area rows (14) or year rows with Q1..Q4 columns (14a)."""
        d = pd.read_excel(path, header=None)
        rows, yr = [], None
        for _, r in d.iterrows():
            lab = str(r[0]).strip()
            if lab.startswith("Source"):
                break
            m = re.match(r"(\d{4})", lab)
            if m and pd.isna(r[1]):
                yr = int(m.group(1))
                continue
            if m and not pd.isna(r[1]):           # 14a layout: year + 4 quarter columns
                for q in range(1, 5):
                    rows.append((pd.Timestamp(int(m.group(1)), 3 * q - 2, 1), US, num(r[q])))
                continue
            for key, geo in [("United States", US), ("West", "West Census Region")]:
                if yr and lab.startswith(key):
                    for q in range(1, 5):
                        rows.append((pd.Timestamp(yr, 3 * q - 2, 1), geo, num(r[q])))
        t = pd.DataFrame(rows, columns=["date", "geo", "value"])
        for geo, g in t.groupby("geo"):
            out.append(frame(g["date"], g["value"], freq="Q", geo_level="nation" if geo == US else "region", geo=geo,
                             source="Census", series=series, units=units, sa=sa, desc=desc,
                             url=CENSUS_HVS + path.name[4:], raw=path,
                             notes="CPS/HVS; 2025Q4 based on Nov-Dec 2025 only (Oct 2025 not collected, funding lapse)"))

    if files["histtab2.xlsx"]:
        hvs_by_quarter_rows(files["histtab2.xlsx"], {1: US, 9: "West Census Region"}, "census_hvs_homeowner_vacancy_rate",
                            "percent", "Homeowner vacancy rate (HVS Table 2)")
    if files["histtab1.xlsx"]:
        hvs_by_quarter_rows(files["histtab1.xlsx"], {1: US, 9: "West Census Region"}, "census_hvs_rental_vacancy_rate",
                            "percent", "Rental vacancy rate (HVS Table 1)")
    if files["histtab14.xlsx"]:
        hvs_by_year_rows(files["histtab14.xlsx"], "census_hvs_homeownership_rate", "percent",
                         "Homeownership rate (HVS Table 14)", "NSA")
    if files["histtab14a.xlsx"]:
        hvs_by_year_rows(files["histtab14a.xlsx"], "census_hvs_homeownership_rate_sa", "percent",
                         "Homeownership rate, seasonally adjusted (HVS Table 14a)", "SA")
    return out


# --------------------------------------------------------------------------------------------------
# 3. FHFA: HPI master, county/ZIP annual HPI, NMDB
# --------------------------------------------------------------------------------------------------
FHFA = "https://www.fhfa.gov"


def pull_fhfa() -> list[pd.DataFrame]:
    out = []
    p = F.fetch(FHFA + "/hpi/download/monthly/hpi_master.csv", RAW / "fhfa" / "hpi_master.csv",
                validate=lambda b: b[:8] == b"hpi_type")
    F.fetch(FHFA + "/document/d/hpi/hpi_dictionary.xlsx", RAW / "fhfa" / "hpi_dictionary.xlsx", validate=pk)
    if p:
        d = pd.read_csv(p, dtype={"place_id": str}, low_memory=False)
        keep_geo = {"USA": ("nation", US), "CA": ("state", CA), "DV_PAC": ("region", "Pacific Census Division")}
        keep_geo.update({k: ("metro", v) for k, v in SOCAL_CBSA.items()})
        d = d[d["place_id"].isin(keep_geo) & d["hpi_type"].isin(["traditional", "distress-free"])]
        for (typ, flav, freq, pid), g in d.groupby(["hpi_type", "hpi_flavor", "frequency", "place_id"]):
            gl, geo = keep_geo[pid]
            if freq == "monthly":
                dates = ymd(g["yr"], g["period"])
                fq = "M"
            else:
                dates = ymd(g["yr"], 3 * g["period"] - 2)
                fq = "Q"
            short = {"purchase-only": "po", "all-transactions": "at", "expanded-data": "exp"}[flav]
            base = f"fhfa_hpi_{short}" + ("_distress_free" if typ == "distress-free" else "")
            desc = f"FHFA HPI, {typ} {flav}, {freq}"
            for col, sa in [("index_nsa", "NSA"), ("index_sa", "SA")]:
                if g[col].notna().any():
                    out.append(frame(dates, g[col], freq=fq, geo_level=gl, geo=geo, source="FHFA",
                                     series=base + ("_sa" if sa == "SA" else ""), units="index (FHFA base, see hpi_master)",
                                     sa=sa, desc=desc, url=FHFA + "/hpi/download/monthly/hpi_master.csv", raw=p,
                                     notes="Bases: PO Jan1991/1991Q1=100; AT 1980Q1=100 (US/state) or 1995Q1=100 (metros)"))
    # annual county + ZIP5 developmental indexes
    p = F.fetch(FHFA + "/hpi/download/annual/hpi_at_county.xlsx", RAW / "fhfa" / "hpi_at_county.xlsx", validate=pk)
    if p:
        d = pd.read_excel(p, header=5, dtype={"FIPS code": str})
        d = d[d["FIPS code"].isin(SOCAL_COUNTY_FIPS)]
        for fips, g in d.groupby("FIPS code"):
            dates = pd.to_datetime(g["Year"].astype(int).astype(str) + "-01-01")
            for col, nm, u in [("HPI with 2000 base", "fhfa_hpi_at_county_annual", "index 2000=100"),
                               ("Annual Change (%)", "fhfa_hpi_at_county_annual_chg", "percent")]:
                out.append(frame(dates, g[col].map(num), freq="A", geo_level="county", geo=SOCAL_COUNTY_FIPS[fips],
                                 source="FHFA", series=nm, units=u, sa="NSA",
                                 desc="FHFA annual all-transactions county HPI (developmental)",
                                 url=FHFA + "/hpi/download/annual/hpi_at_county.xlsx", raw=p, notes=f"FIPS {fips}"))
    p = F.fetch(FHFA + "/hpi/download/annual/hpi_at_zip5.xlsx", RAW / "fhfa" / "hpi_at_zip5.xlsx", validate=pk)
    if p:
        d = pd.read_excel(p, header=5, dtype={"Five-Digit ZIP Code": str})
        z = d["Five-Digit ZIP Code"].str.zfill(5)
        d = d[z.str[:3].astype(int).between(900, 930)].copy()
        d["zip"] = z
        d["date"] = pd.to_datetime(d["Year"].astype(int).astype(str) + "-01-01")
        for col, nm, u in [("HPI with 2000 base", "fhfa_hpi_at_zip5_annual", "index 2000=100"),
                           ("Annual Change (%)", "fhfa_hpi_at_zip5_annual_chg", "percent")]:
            t = pd.DataFrame({"date": d["date"], "value": d[col].map(num), "freq": "A", "geo_level": "zip",
                              "geo": d["zip"], "source": "FHFA", "series": nm, "units": u, "sa": "NSA", "vintage": VINTAGE})
            out.append(t.dropna(subset=["value"])[TIDY])
            META[("FHFA", nm, "SoCal ZIP5 (prefixes 900-930)", "A")] = dict(
                description="FHFA annual all-transactions ZIP5 HPI (developmental)", units=u, sa="NSA", geo_level="zip",
                url=FHFA + "/hpi/download/annual/hpi_at_zip5.xlsx", raw_file="data/raw/fhfa/hpi_at_zip5.xlsx",
                notes="ZIP prefixes 900-930 (LA, Orange, San Diego, Riverside, San Bernardino, Ventura + some neighbouring areas); no county crosswalk applied")
    # NMDB aggregate statistics
    nmdb = FHFA + "/document/d/nmdb/"
    F.fetch(nmdb + "nmdb-aggregate-statistics-data-dictionary-technical-notes-2026q1.pdf",
            RAW / "fhfa" / "nmdb-aggregate-statistics-data-dictionary-technical-notes-2026q1.pdf")
    units = {"TOT_LOANS": "thousands of mortgages", "TOT_UPB": "billions of dollars", "TOT_LOANAMT": "billions of dollars",
             "AVE_PAYMENT": "dollars per month", "AVE_MTMLTV": "percent", "AVE_INTRATE": "percent",
             "AVE_VANTAGESCR": "VantageScore 3.0", "AVE_AGE_LOAN": "months"}
    for fam, nm in [("outstanding-mortgage-statistics", "nmdb_out"), ("mortgage-performance-statistics", "nmdb_perf")]:
        for geo_file, geo_name, gl in [("national-census-areas", US, "nation"), ("states", CA, "state")]:
            fn = f"nmdb-{fam}-{geo_file}-quarterly.zip"
            p = F.fetch(nmdb + fn, RAW / "fhfa" / fn, validate=pk)
            if not p:
                GAPS.append((f"FHFA NMDB {fam} {geo_file}", "download failed", ""))
                continue
            zf = zipfile.ZipFile(p)
            d = pd.read_csv(zf.open(zf.namelist()[0]))
            d = d[(d["GEONAME"] == geo_name) & (d["MARKET"] == "All Mortgages")]
            d["date"] = ymd(d["YEAR"], 3 * d["QUARTER"] - 2)
            for sid, g in d.groupby("SERIESID"):
                g = g[g["SUPPRESSED"] == 0]
                for vcol, suf, wdesc in [("VALUE1", "", "loan-count weighted"), ("VALUE2", "_upbw", "UPB-dollar weighted")]:
                    if vcol in g.columns and g[vcol].notna().any():
                        out.append(frame(g["date"], g[vcol], freq="Q", geo_level=gl, geo=geo_name, source="FHFA",
                                         series=f"{nm}_{sid.lower()}{suf}", units=units.get(sid, "percent"), sa="NSA",
                                         desc=f"NMDB {fam.replace('-', ' ')}: {sid} ({wdesc}), all mortgages",
                                         url=nmdb + fn, raw=p, notes="quarter = end-of-quarter status; date set to quarter start"))
    return out


# --------------------------------------------------------------------------------------------------
# 4. NY Fed Household Debt & Credit
# --------------------------------------------------------------------------------------------------
def _hhdc_quarter(lbl):
    m = re.fullmatch(r"(\d{2}):Q([1-4])", str(lbl).strip())
    if not m:
        return None
    y = int(m.group(1))
    y += 1900 if y >= 90 else 2000
    return pd.Timestamp(y, 3 * int(m.group(2)) - 2, 1)


def pull_nyfed() -> list[pd.DataFrame]:
    out = []
    base = "https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/xls/"
    # find the latest available quarterly workbook (soft-404s return HTML, rejected by the PK check)
    today = dt.date.today()
    cands = []
    for y in range(today.year, today.year - 2, -1):
        for q in range(4, 0, -1):
            if (y, q) <= (today.year, (today.month - 1) // 3 + 1):
                cands.append(f"{y}q{q}")
    p, used = None, None
    for c in cands:
        dest = RAW / "nyfed" / f"hhd_c_report_{c}.xlsx"
        p = F.fetch(base + f"hhd_c_report_{c}.xlsx", dest, retries=1, validate=pk)
        if p:
            used = c
            break
    F.fetch("https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/data_dictionary_HHDC.pdf",
            RAW / "nyfed" / "data_dictionary_HHDC.pdf", retries=1)
    if not p:
        GAPS.append(("NY Fed HHDC workbook", "no hhd_c_report_<yyyy>q<q>.xlsx could be downloaded", ""))
        return out
    url = base + f"hhd_c_report_{used}.xlsx"
    x = pd.ExcelFile(p)

    def nat(sheet, colmap, units, desc_prefix, label_col=0):
        d = x.parse(sheet, header=None)
        d["date"] = d[label_col].map(_hhdc_quarter)
        d = d[d["date"].notna()]
        for c, (series, desc) in colmap.items():
            out.append(frame(d["date"], d[c].map(num), freq="Q", geo_level="nation", geo=US, source="NYFed",
                             series=series, units=units, sa="NSA", desc=f"{desc_prefix}: {desc}", url=url, raw=p,
                             notes=f"NY Fed CCP/Equifax, sheet '{sheet}' of report {used}"))

    nat("Page 3 Data", {1: ("nyfed_mortgage_balance", "mortgage debt balance"),
                        7: ("nyfed_total_debt_balance", "total household debt balance")},
        "trillions of dollars", "Total debt balance and composition")
    nat("Page 6 Data", {1: ("nyfed_mort_orig_score_lt620", "credit score <620"),
                        2: ("nyfed_mort_orig_score_620_659", "credit score 620-659"),
                        3: ("nyfed_mort_orig_score_660_719", "credit score 660-719"),
                        4: ("nyfed_mort_orig_score_720_759", "credit score 720-759"),
                        5: ("nyfed_mort_orig_score_760plus", "credit score 760+"),
                        7: ("nyfed_mort_orig_total", "total")},
        "billions of dollars (quarterly)", "Mortgage origination volume by credit score")
    nat("Page 7 Data", {1: ("nyfed_mort_orig_score_median", "median"),
                        2: ("nyfed_mort_orig_score_p25", "25th percentile"),
                        3: ("nyfed_mort_orig_score_p10", "10th percentile")},
        "Equifax Riskscore 3.0", "Credit score at mortgage origination")
    nat("Page 12 Data", {1: ("nyfed_pct_bal_90plus_mortgage", "mortgage"),
                         2: ("nyfed_pct_bal_90plus_heloc", "HE revolving"),
                         7: ("nyfed_pct_bal_90plus_all", "all debt")},
        "percent of balance", "Percent of balance 90+ days delinquent")
    nat("Page 15 Data", {1: ("nyfed_mort_trans_current_to_30_60", "current to 30-60 days late"),
                         2: ("nyfed_mort_trans_current_to_90plus", "current to 90+ days late")},
        "percent of current mortgage balance (quarterly)", "Transition rates for current mortgage accounts")
    nat("Page 17 Data", {1: ("nyfed_new_foreclosures", "consumers with new foreclosure notation"),
                         2: ("nyfed_new_bankruptcies", "consumers with new bankruptcy notation")},
        "thousands of consumers (quarterly)", "Number of consumers with new foreclosures and bankruptcies")

    def state(sheet, series, units, desc):
        d = x.parse(sheet, header=None)
        hdr_row = d.index[d.apply(lambda r: _hhdc_quarter(r.iloc[1]) is not None, axis=1)][0]
        dates = d.loc[hdr_row].map(_hhdc_quarter)
        for code, geo, gl in [("CA", CA, "state"), ("ALL", US, "nation")]:
            r = d[d[0].astype(str).str.strip() == code]
            if r.empty:
                continue
            r = r.iloc[0]
            cols = [c for c in d.columns if dates[c] is not None]
            out.append(frame([dates[c] for c in cols], [num(r[c]) for c in cols], freq="Q", geo_level=gl, geo=geo,
                             source="NYFed", series=series, units=units, sa="NSA", desc=desc, url=url, raw=p,
                             notes=f"sheet '{sheet}'; 'ALL' row = national figure in the state chart"))

    state("Page 36 Data", "nyfed_pct_mort_bal_90plus_state", "percent of mortgage balance",
          "Percent of mortgage debt 90+ days late (state chart)")
    state("Page 39 Data", "nyfed_pct_consumers_new_foreclosure_state", "percent of consumers with credit report",
          "Percent of consumers with new foreclosures (state chart)")
    state("Page 35 Data", "nyfed_pct_bal_90plus_all_state", "percent of balance",
          "Percent of all debt balance 90+ days late (state chart)")
    return out


# --------------------------------------------------------------------------------------------------
# 5. Freddie Mac PMMS
# --------------------------------------------------------------------------------------------------
def pull_pmms() -> list[pd.DataFrame]:
    out = []
    F.fetch("https://www.freddiemac.com/pmms/docs/historicalweeklydata.xlsx",
            RAW / "freddiemac" / "historicalweeklydata.xlsx", validate=pk)
    url = "https://www.freddiemac.com/pmms/docs/PMMS_history.csv"
    p = F.fetch(url, RAW / "freddiemac" / "PMMS_history.csv", validate=lambda b: b[:4] == b"date")
    if not p:
        GAPS.append(("Freddie Mac PMMS history", "download failed", "FRED MORTGAGE30US/15US if available"))
        return out
    d = pd.read_csv(p)
    d["date"] = pd.to_datetime(d["date"], format="%m/%d/%Y")
    cols = {"pmms30": ("pmms_30y_frm", "30-year fixed-rate mortgage average rate", "percent"),
            "pmms30p": ("pmms_30y_frm_points", "30-year FRM fees & points", "percent of loan amount"),
            "pmms15": ("pmms_15y_frm", "15-year fixed-rate mortgage average rate", "percent"),
            "pmms15p": ("pmms_15y_frm_points", "15-year FRM fees & points", "percent of loan amount"),
            "pmms51": ("pmms_5_1_arm", "5/1 hybrid ARM average rate (discontinued Nov 2022)", "percent"),
            "pmms51p": ("pmms_5_1_arm_points", "5/1 ARM fees & points", "percent of loan amount"),
            "pmms51m": ("pmms_5_1_arm_margin", "5/1 ARM margin", "percent"),
            "pmms51spread": ("pmms_30y_minus_5_1_spread", "30y FRM minus 5/1 ARM spread", "percentage points")}
    for c, (series, desc, u) in cols.items():
        v = pd.to_numeric(d[c].astype(str).str.strip().replace({"": None, "nan": None}), errors="coerce")
        if v.notna().sum() == 0:
            continue
        f = frame(d["date"], v, freq="W", geo_level="nation", geo=US, source="FreddieMac", series=series, units=u,
                  sa="NSA", desc=f"Freddie Mac PMMS: {desc}", url=url, raw=p, notes="week date = Thursday release date")
        out += [f, month_avg(f)]
    return out


# --------------------------------------------------------------------------------------------------
# 6. Federal Reserve Board DDP (H.15 rates, CHGDEL delinquency, FOR debt service ratios)
# --------------------------------------------------------------------------------------------------
def _sdmx_series(xml: str, wanted: set[str]) -> dict[str, pd.Series]:
    res = {}
    for m in re.finditer(r'<kf:Series ([^>]*)>(.*?)</kf:Series>', xml, re.S):
        name = re.search(r'SERIES_NAME="([^"]+)"', m.group(1)).group(1)
        if name not in wanted:
            continue
        vals = {}
        for tag in re.findall(r"<frb:Obs ([^>]*)/?>", m.group(2)):
            a = dict(re.findall(r'(\w+)="([^"]*)"', tag))
            if a.get("OBS_STATUS", "A") != "A" or a.get("OBS_VALUE") in (None, "", "-9999"):
                continue                     # ND / NC / missing observations
            vals[a["TIME_PERIOD"]] = float(a["OBS_VALUE"])
        res[name] = pd.Series(vals, dtype=float)
    return res


def pull_fed_board() -> list[pd.DataFrame]:
    out = []
    specs = {
        "H15": [("RIFSPFF_N.M", "frb_fed_funds_effective", "percent", "Federal funds effective rate, monthly average (= FRED FEDFUNDS)"),
                ("RIFLGFCY10_N.M", "frb_treasury_10y", "percent", "10-year Treasury constant maturity, monthly average (FRED DGS10 is daily)"),
                ("RIFLGFCY02_N.M", "frb_treasury_2y", "percent", "2-year Treasury constant maturity, monthly average")],
        "CHGDEL": [("STFBQDSS%STFBAILSS_XEOP_XDO_MA.Q", "frb_delinq_resid_re_all_banks_sa", "percent",
                    "Delinquency rate, residential real estate loans (booked in domestic offices), all commercial banks, SA (= FRED DRSFRMACBS)"),
                   ("STFBQDSS%STFBAILSS_XEOP_XDO_MA_N.Q", "frb_delinq_resid_re_all_banks", "percent",
                    "Delinquency rate, residential real estate loans, all commercial banks, NSA"),
                   ("STFBQDSS%STFBAILSS_XEOP_XDO_XS1A2_MA.Q", "frb_delinq_resid_re_top100_sa", "percent",
                    "Delinquency rate, residential real estate loans, 100 largest banks, SA (= FRED DRSFRMT100S)")],
        "FOR": [("DTFD%YPD.Q", "frb_dsr_total", "percent of disposable personal income", "Household debt service ratio, total (= FRED TDSP)"),
                ("DTFM%YPD.Q", "frb_dsr_mortgage", "percent of disposable personal income", "Household debt service ratio, mortgage (= FRED MDSP)"),
                ("DTFC%YPD.Q", "frb_dsr_consumer", "percent of disposable personal income", "Household debt service ratio, consumer debt")],
    }
    for rel, wanted in specs.items():
        url = f"https://www.federalreserve.gov/datadownload/Output.aspx?rel={rel}&filetype=zip"
        p = F.fetch(url, RAW / "fed_board" / f"FRB_{rel}_ddp.zip", validate=pk)
        if not p:
            GAPS.append((f"Federal Reserve DDP {rel}", "download failed", ""))
            continue
        zf = zipfile.ZipFile(p)
        xml = zf.read(f"{rel}_data.xml").decode("utf-8", "replace")
        got = _sdmx_series(xml, {w[0] for w in wanted})
        for sid, series, u, desc in wanted:
            s = got.get(sid)
            if s is None or s.dropna().empty:
                GAPS.append((f"FRB {rel} {sid}", "series not found in DDP package", ""))
                continue
            idx = pd.to_datetime(s.index)
            if sid.endswith(".Q"):
                idx = idx.to_period("Q").to_timestamp()
                fq = "Q"
            else:
                idx = idx.to_period("M").to_timestamp()
                fq = "M"
            out.append(frame(idx, s.values, freq=fq, geo_level="nation", geo=US, source="FRB", series=series, units=u,
                             sa="SA" if (sid.endswith("_MA.Q") or rel == "FOR") else "NSA",
                             desc=f"{desc} [DDP {rel} {sid}]", url=url, raw=p))
    return out


# --------------------------------------------------------------------------------------------------
# 7. Shiller long-run home prices
# --------------------------------------------------------------------------------------------------
def pull_shiller() -> list[pd.DataFrame]:
    p = F.fetch("https://shillerdata.com/", RAW / "shiller" / "shillerdata_index.html", retries=2)
    if not p:
        GAPS.append(("Shiller US home price index since 1890 (Fig3-1)",
                     "shillerdata.com TLS connection reset by peer through the sandbox proxy on every attempt",
                     "none; FHFA AT index (1975+), Census new-home median price (1963+) and Case-Shiller via FRED (1987+) are the longest available"))
        return []
    html = p.read_text(errors="replace")
    links = re.findall(r'href="([^"]+\.xlsx?[^"]*)"', html, re.I)
    link = next((u for u in links if "fig3" in u.lower()), None)
    if not link:
        GAPS.append(("Shiller Fig3-1 home price file", "no Fig3-1 link found on shillerdata.com", ""))
        return []
    link = "https:" + link if link.startswith("//") else link
    host = re.match(r"https?://([^/]+)", link).group(1)
    allowed = ("shillerdata.com",)  # CONVENTIONS.md section 8 allowlist (relevant subset)
    if not host.endswith(allowed):
        GAPS.append(("Shiller US home price index since 1890 (Fig3-1)",
                     f"shillerdata.com links the file on {host} ({link.split('?')[0]}), a host outside the sandbox allowlist "
                     "(also unresolvable from the WebFetch tool); img1.wsimg.com must be allowed in the session's network settings to fetch it", "none; longest official alternatives: FHFA AT index (1975+), Census new-home median price (1963+)"))
        return []
    q = F.fetch(link, RAW / "shiller" / "Fig3-1.xls", validate=cfb)
    if not q:
        GAPS.append(("Shiller Fig3-1 home price file", f"download failed ({link})", ""))
    return []  # parsing added once the file layout is known


# --------------------------------------------------------------------------------------------------
# Outputs
# --------------------------------------------------------------------------------------------------
def write(df: pd.DataFrame, name: str) -> Path:
    df = df.sort_values(["series", "geo", "freq", "date"]).reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = df["value"].astype(float)
    path = CLEAN / f"a_{name}.parquet"
    df.to_parquet(path, index=False)
    df.to_csv(path.with_suffix(".csv"), index=False)
    return path


GAP_NOTES = """## Context and substitutes (written by agent a)

* **FRED via the sandbox proxy failed for the whole pull window** (every request to fred.stlouisfed.org ended in an empty
  reply after ~30 s; HTTP/2 INTERNAL_ERROR). The FRED CSVs were instead retrieved with the Claude WebFetch tool (outside the
  sandbox proxy) from the same fredgraph.csv URLs; the returned CSV bytes were saved unchanged to data/raw/fred/<ID>.csv and
  logged in data/raw/_logs/a.log ("via Claude WebFetch tool"). The script reuses those cached files; with --refresh it tries
  the proxy again. All 73 IDs in code/a_fred_list.py were obtained (after the ID corrections below).
* **ID corrections:** CAVENT1URN does not exist (404); Ventura County unemployment is CAVENT2URN (FRED search). FRED has no
  current Los Angeles-Long Beach-Anaheim (BLS S49A) or Riverside (S49C) CPI: CUURS49ASA0/CUURS49ESA0/CUURS49CSA0 return 404.
  Pulled instead: CUURA421SA0 (LA-Riverside-Orange CMSA, monthly, discontinued 2017-12), CUURA424SA0 (San Diego monthly,
  1965-1986) and CUUSA424SA0 (San Diego-Carlsbad, annual 1984-2025). NHSUSSPT is "New Houses Sold by Sales Price, Total"
  (NSA, 2020+), not for-sale inventory; NHFSEPUCS is for-sale *under construction* (SA), not completed.
* **Still missing:** monthly LA/Riverside CPI after 2017-12 and San Diego monthly CPI after 1986 (BLS download host returned
  HTTP 403 to the required User-Agent); Shiller 1890+ index (below).
* **Debt service ratios:** the Fed DDP package (FOR) ends 2024Q1 at the old vintage (mortgage DSR ~4.0%); FRED MDSP/TDSP
  start 2005Q1 and run to 2026Q3 at a different level (MDSP 5.82 in 2026Q3), i.e. a revised series. Do not splice.
* **Primary-source substitutes already in the outputs (no splicing):**
  MORTGAGE30US/15US/5US -> Freddie Mac PMMS history (`a_freddiemac_pmms`, identical source);
  HOUST/PERMIT -> Census NRC (`census_nrc_*_total_saar`); HSN1F -> `census_nrs_sold_saar`; MSACSR -> `census_nrs_months_supply_sa`;
  NHSUSSPT -> `census_nrs_for_sale_sa`; NHFSEPUCS -> `census_nrs_for_sale_completed_sa`; MSPUS/ASPUS -> `census_nrs_*_price_q`
  (Census Table Q6, new houses sold, which is FRED's source for MSPUS/ASPUS);
  RHORUSQ156N/RHVRUSQ156N/RRVRUSQ156N -> Census HVS tables 14/2/1; USSTHPI/HPIPONM226S/N/CASTHPI/ATNHPIUS* -> FHFA HPI master
  (`a_fhfa`); FEDFUNDS -> `frb_fed_funds_effective`; DGS10 -> `frb_treasury_10y` (monthly avg; T10Y2Y can be formed from
  `frb_treasury_10y` - `frb_treasury_2y`, not done here); DRSFRMACBS/DRSFRMT100S -> `frb_delinq_resid_re_*`
  (residential real estate loans, Fed CHGDEL release - FRED's source); MDSP/TDSP -> `frb_dsr_*`.
* The primary-source versions above are kept alongside the FRED copies (separate `source`), for cross-checks.
* **NAR on FRED** (EXHOSLUSM495S, HOSINVUSM495N, HOSMEDUSM052N, HOSSUPUSM673N, FIXHAI) carries only the latest 13 months
  (2025-11 to 2026-11) because of NAR licensing; long NAR history must come from NAR directly.
* **PMMS:** in Freddie Mac's history file the 5/1 ARM, fees & points, margin and spread columns stop at 2022-11-10;
  30y and 15y continue weekly to 2026-12-10. (FRED MORTGAGE5US would also stop there.)
* **FHFA HPI master** has monthly purchase-only indexes only for the US and Census divisions; California and SoCal metros are
  quarterly. County and ZIP5 annual indexes are FHFA "developmental" series last updated 2026-03-31 (data through 2025).
* **NY Fed HHDC:** state charts cover 11 states incl. CA; there is no county/metro breakdown in the workbook.
"""


def build_logs(outputs: dict[str, pd.DataFrame]) -> None:
    pulled = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for fname, df in outputs.items():
        g = df.copy()
        g["geo_key"] = g["geo"].where(g["geo_level"] != "zip", "SoCal ZIP5 (prefixes 900-930)")
        for (src, ser, geo, fq), s in g.groupby(["source", "series", "geo_key", "freq"]):
            m = META.get((src, ser, geo, fq), {})
            rows.append(dict(source=src, series_id=ser, description=m.get("description", ""),
                             url_or_endpoint=m.get("url", ""), pull_date_utc=pulled, frequency=fq,
                             units=m.get("units", s["units"].iloc[0]), sa=m.get("sa", s["sa"].iloc[0]), geography=geo,
                             coverage_start=s["date"].min().date().isoformat(), coverage_end=s["date"].max().date().isoformat(),
                             raw_file=m.get("raw_file", ""), notes=(m.get("notes", "") + f"; output a_{fname}").strip("; ")))
    pd.DataFrame(rows).to_csv(DATA / "sources_log_a.csv", index=False)

    lines = ["# Gaps — agent a (national macro/housing + CA/SoCal official series)", "",
             f"Generated by `code/01a_pull_national.py` on {pulled}. Items requested but not obtained, why, and substitutes.", "",
             "| Requested item | Why not obtained | Substitute used |", "|---|---|---|"]
    seen = set()
    for item, why, sub in GAPS:
        if item in seen:
            continue
        seen.add(item)
        lines.append(f"| {item} | {why} | {sub or '—'} |")
    lines += ["", GAP_NOTES]
    (DATA / "gaps_a.md").write_text("\n".join(lines) + "\n")


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    groups = {
        "fred": pull_fred,
        "census": pull_census,
        "fhfa": pull_fhfa,
        "nyfed_hhdc": pull_nyfed,
        "freddiemac_pmms": pull_pmms,
        "fed_board": pull_fed_board,
        "shiller": pull_shiller,
    }
    outputs = {}
    for name, fn in groups.items():
        frames = [f for f in fn() if f is not None and not f.empty]
        if not frames:
            print(f"[{name}] no data")
            continue
        df = pd.concat(frames, ignore_index=True)
        if name == "fhfa":   # keep the big ZIP panel in its own file
            z = df["geo_level"] == "zip"
            outputs["fhfa_zip_annual"] = df[z]
            df = df[~z]
        outputs[name] = df
    for name, df in outputs.items():
        p = write(df, name)
        print(f"wrote {p.name}: {len(df):,} rows, {df['series'].nunique()} series")
    build_logs(outputs)
    print(f"gaps: {len(GAPS)}")


if __name__ == "__main__":
    main()
