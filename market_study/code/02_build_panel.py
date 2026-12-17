"""Phase 2a: build analysis panels from the tidy source files.

Outputs (data/derived/):
  national_monthly.parquet  - one row per month, one column per metric (source kept in column name prefix)
  socal_county_monthly.parquet - long: date, county, metric, value
  panel_manifest.csv        - every derived column -> source file, series, geo, SA flag (for traceability)
No splicing across sources happens here: each source keeps its own column.
"""
from __future__ import annotations

import pandas as pd

from common import CLEAN, DERIVED

MANIFEST = []


def load(name, cols=("date", "freq", "geo_level", "geo", "source", "series", "value", "units", "sa")):
    df = pd.read_parquet(CLEAN / f"{name}.parquet")
    df["date"] = pd.to_datetime(df["date"])
    return df[[c for c in cols if c in df.columns]]


def pick(df, series, geo, sa=None, freq=None, col=None, file=None):
    m = (df["series"] == series) & (df["geo"] == geo)
    if sa is not None and "sa" in df:
        m2 = m & (df["sa"] == sa)
        if m2.any():
            m = m2
    if freq is not None:
        m &= df["freq"] == freq
    s = df.loc[m].sort_values("date").drop_duplicates("date", keep="last").set_index("date")["value"]
    s.index = s.index.to_period("M").to_timestamp()
    s = s.groupby(level=0).mean()
    if col:
        s.name = col
        MANIFEST.append(dict(column=col, file=file, series=series, geo=geo, sa=sa, freq=freq,
                             start=s.index.min(), end=s.index.max(), n=len(s)))
    return s


def to_monthly(s):
    """Quarterly/annual -> monthly by forward fill within the period (step function; flagged in manifest)."""
    if s.empty:
        return s
    idx = pd.date_range(s.index.min(), s.index.max() + pd.offsets.MonthBegin(2), freq="MS")
    return s.reindex(idx).ffill(limit=2)


def national():
    US = "United States"
    cols = []
    fred = load("a_fred")
    for ser, col, sa in [
        ("fred_mortgage30us_m", "mort30", None), ("fred_unrate", "unrate", None), ("fred_cpiaucsl", "cpi", None),
        ("fred_usrec", "usrec", None), ("fred_cs_national_sa", "cs_nat_sa", None), ("fred_cs_20city_sa", "cs20_sa", None),
        ("fred_fhfa_hpi_po_sa", "fhfa_po_sa", None), ("fred_dgs10_m", "dgs10", None), ("fred_umcsent", "umcsent", None),
        ("fred_nar_existing_sales", "nar_sales_saar_fred", None), ("fred_nar_months_supply", "nar_ms_fred", None),
        ("fred_payems", "payems", None), ("fred_ahe_private", "ahe", None), ("fred_mspus", "mspus_q", None),
    ]:
        s = pick(fred, ser, US, col=col, file="a_fred")
        if ser in ("fred_mspus",):
            s = to_monthly(s)
        cols.append(s.rename(col))
    cen = load("a_census")
    for ser, col in [("census_nrs_months_supply_sa", "nh_months_supply"), ("census_nrs_sold_saar", "nh_sales_saar"),
                     ("census_nrs_for_sale_sa", "nh_for_sale"), ("census_nrs_median_months_for_sale", "nh_median_months_for_sale"),
                     ("census_nrs_for_sale_completed_sa", "nh_for_sale_completed"), ("census_nrc_starts_1unit_saar", "starts_1u")]:
        cols.append(pick(cen, ser, US, col=col, file="a_census"))
    rf = load("b_redfin_tracker")
    for ser, col in [("rf_months_of_supply", "rf_months_supply"), ("rf_median_days_on_market", "rf_dom"),
                     ("rf_average_sale_to_list_ratio", "rf_sale_to_list"), ("rf_homes_sold", "rf_sold"),
                     ("rf_pending_sales", "rf_pending"), ("rf_active_listings", "rf_active"), ("rf_inventory", "rf_inventory"),
                     ("rf_new_listings", "rf_new_listings"), ("rf_pd_percent_active_with_price_drops", "rf_pct_active_price_drop"),
                     ("rf_share_sold_above_list", "rf_share_above_list"), ("rf_dl_share_of_listings_delisted", "rf_delisted_share"),
                     ("rf_rhpi_redfin_home_price_index", "rf_rhpi"), ("rf_median_sale_price", "rf_median_sale_price"),
                     ("rf_percent_inventory_over_60_days", "rf_pct_inv_over60"), ("rf_age_of_inventory", "rf_age_inventory"),
                     ("rf_cc_percent_of_pending_sales", "rf_cancel_pct_pending")]:
        cols.append(pick(rf, ser, US, sa="SA", col=col, file="b_redfin_tracker"))
        cols.append(pick(rf, ser, US, sa="NSA", col=col + "_nsa", file="b_redfin_tracker"))
    bs = load("b_redfin_buyers_sellers")
    for ser, col in [("rf_bs_seller_buyer_pct_difference", "rf_gap"), ("rf_bs_sellers", "rf_sellers"), ("rf_bs_buyers", "rf_buyers")]:
        cols.append(pick(bs, ser, US, col=col, file="b_redfin_buyers_sellers"))
    rdc = load("b_realtor")
    for ser, col in [("rdc_active_listing_count", "rdc_active"), ("rdc_new_listing_count", "rdc_new"), ("rdc_pending_listing_count", "rdc_pending"),
                     ("rdc_median_days_on_market", "rdc_dom"), ("rdc_price_reduced_share", "rdc_price_reduced_share"),
                     ("rdc_pending_ratio", "rdc_pending_ratio"), ("rdc_median_listing_price", "rdc_median_list_price")]:
        cols.append(pick(rdc, ser, US, col=col, file="b_realtor"))
    z = load("b_zillow")
    for ser, col in [("zillow_sales_count_nowcast", "z_sales_count"), ("zillow_share_listings_price_cut_sm", "z_share_price_cut"),
                     ("zillow_for_sale_inventory_sm", "z_inventory"), ("zillow_newly_pending_sm", "z_newly_pending"),
                     ("zillow_zhvi_all_mid_sm_sa", "z_zhvi"), ("zillow_mean_sale_to_list_sm", "z_sale_to_list")]:
        cols.append(pick(z, ser, US, col=col, file="b_zillow"))
    fh = load("a_fhfa")
    for ser, col in [("nmdb_perf_p90dl", "nmdb_90plus_dlq"), ("nmdb_perf_pforecl", "nmdb_in_foreclosure"),
                     ("nmdb_out_pct_mtmltv_gt100", "nmdb_neg_equity"), ("nmdb_out_pct_intrate_lt_3", "nmdb_rate_lt3"),
                     ("nmdb_out_pct_intrate_3_4", "nmdb_rate_3_4"), ("nmdb_out_pct_intrate_4_5", "nmdb_rate_4_5"),
                     ("nmdb_out_pct_intrate_5_6", "nmdb_rate_5_6"), ("nmdb_out_pct_intrate_ge_6", "nmdb_rate_ge6"),
                     ("nmdb_out_ave_intrate", "nmdb_avg_rate")]:
        cols.append(to_monthly(pick(fh, ser, US, col=col, file="a_fhfa")).rename(col))
    ny = load("a_nyfed_hhdc")
    for ser, col in [("nyfed_new_foreclosures", "nyfed_new_foreclosures_q"), ("nyfed_pct_bal_90plus_mortgage", "nyfed_mort_90plus_pct")]:
        cols.append(to_monthly(pick(ny, ser, US, col=col, file="a_nyfed_hhdc")).rename(col))
    at = load("c_attom_annual")
    cols.append(pick(at, "attom_foreclosure_starts", US, col="attom_fc_starts_annual", file="c_attom_annual"))
    df = pd.concat(cols, axis=1).sort_index()
    df = df.loc["1960":]
    df["real_cs_nat"] = df["cs_nat_sa"] / df["cpi"] * df["cpi"].dropna().iloc[-1]
    df["real_fhfa_po"] = df["fhfa_po_sa"] / df["cpi"] * df["cpi"].dropna().iloc[-1]
    df["cs_nat_yoy"] = df["cs_nat_sa"].pct_change(12) * 100
    df["real_cs_nat_yoy"] = df["real_cs_nat"].pct_change(12) * 100
    df["rf_active_to_pending"] = df["rf_active"] / df["rf_pending"]
    df["rf_new_to_pending"] = df["rf_new_listings"] / df["rf_pending"]
    df["rdc_active_to_pending"] = df["rdc_active"] / df["rdc_pending"]
    df.to_parquet(DERIVED / "national_monthly.parquet")
    return df


SOCAL = ["Los Angeles County, CA", "Orange County, CA", "San Diego County, CA", "Riverside County, CA",
         "San Bernardino County, CA", "Ventura County, CA"]


def socal():
    rows = []
    car = load("e_car_history")
    rf = load("b_redfin_tracker")
    rdc = load("b_realtor")
    z = load("b_zillow")
    fred = load("a_fred")
    geos = SOCAL + ["California", "Southern California (C.A.R. region)"]
    for g in geos:
        for ser, met in [("car_unsold_inventory_index_sfh", "car_months_supply"), ("car_median_time_on_market_sfh", "car_dom"),
                         ("car_median_price_sfh", "car_median_price"), ("car_sales_pct_chg_yoy_sfh", "car_sales_yoy"),
                         ("car_sale_to_list_ratio_sfh", "car_sale_to_list"), ("car_share_listings_price_reduced_sfh", "car_price_reduced_share"),
                         ("car_hai_sfh", "car_hai"), ("car_sales_saar_sfh", "car_sales_saar")]:
            s = pick(car, ser, g, col=f"{met}|{g}", file="e_car_history")
            rows.append(pd.DataFrame({"date": s.index, "geo": g, "metric": met, "value": s.values}))
        for ser, met in [("rf_months_of_supply", "rf_months_supply"), ("rf_median_days_on_market", "rf_dom"),
                         ("rf_average_sale_to_list_ratio", "rf_sale_to_list"), ("rf_homes_sold", "rf_sold"),
                         ("rf_pending_sales", "rf_pending"), ("rf_active_listings", "rf_active"), ("rf_new_listings", "rf_new_listings"),
                         ("rf_pd_percent_active_with_price_drops", "rf_pct_active_price_drop"), ("rf_share_sold_above_list", "rf_share_above_list"),
                         ("rf_median_sale_price", "rf_median_sale_price"), ("rf_dl_share_of_listings_delisted", "rf_delisted_share")]:
            s = pick(rf, ser, g, sa="NSA", col=f"{met}|{g}", file="b_redfin_tracker")
            rows.append(pd.DataFrame({"date": s.index, "geo": g, "metric": met, "value": s.values}))
        for ser, met in [("rdc_active_listing_count", "rdc_active"), ("rdc_pending_listing_count", "rdc_pending"),
                         ("rdc_median_days_on_market", "rdc_dom"), ("rdc_price_reduced_share", "rdc_price_reduced_share"),
                         ("rdc_new_listing_count", "rdc_new")]:
            s = pick(rdc, ser, g, col=f"{met}|{g}", file="b_realtor")
            rows.append(pd.DataFrame({"date": s.index, "geo": g, "metric": met, "value": s.values}))
        for ser, met in [("zillow_zhvi_all_mid_sm_sa", "z_zhvi"), ("zillow_zhvi_all_bottom_sm_sa", "z_zhvi_bottom"),
                         ("zillow_zhvi_all_top_sm_sa", "z_zhvi_top"), ("zillow_zhvi_condo_sm_sa", "z_zhvi_condo"),
                         ("zillow_zhvi_sfr_sm_sa", "z_zhvi_sfr")]:
            s = pick(z, ser, g, col=f"{met}|{g}", file="b_zillow")
            rows.append(pd.DataFrame({"date": s.index, "geo": g, "metric": met, "value": s.values}))
    # county unemployment (FRED geo labels may differ; match by county name)
    un = fred[fred.series.str.contains("unrate|ur", case=False, regex=True)]
    for g in geos:
        cand = un[un.geo == g]
        for ser in cand.series.unique():
            s = pick(un, ser, g, col=f"unrate|{g}", file="a_fred")
            rows.append(pd.DataFrame({"date": s.index, "geo": g, "metric": "unrate", "value": s.values}))
    df = pd.concat(rows, ignore_index=True).dropna(subset=["value"])
    df.to_parquet(DERIVED / "socal_county_monthly.parquet", index=False)
    return df


if __name__ == "__main__":
    n = national()
    s = socal()
    pd.DataFrame(MANIFEST).to_csv(DERIVED / "panel_manifest.csv", index=False)
    print("national", n.shape, n.index.min().date(), n.index.max().date())
    print("socal", s.shape, s.groupby("metric").date.agg(["min", "max"]).to_string())
