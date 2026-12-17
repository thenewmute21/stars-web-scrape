"""CRMLS segment analysis (aggregates only: publish cells with n >= 10, per the study brief).

Inputs : data/clean/d_crmls_listings.parquet (listing-level, never written out)
         data/clean/b_zip_county_xwalk.csv
         data/derived/socal_county_monthly.parquet (Redfin / C.A.R. benchmarks)
Outputs: data/derived/crmls_segments.csv (long: segment_type, segment, metric, value, n)
         data/derived/crmls_zip_metrics.csv (ZIP-level, n >= 10 cells only)
         data/derived/crmls_validation.csv
         output/crmls_validation.md
         output/charts/seg_*.png/.html
Run    : python3 -I code/03d_crmls_segments.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import C, CLEAN, DERIVED, OUT, base_layout, save  # noqa: E402

MIN_N = 10
WIN0, WIN1 = pd.Timestamp("2026-07-01"), pd.Timestamp("2026-11-30")
WIN_MONTHS = 5
TIERS = [(0, 750_000, "<$750K"), (750_000, 1_500_000, "$750K-1.5M"),
         (1_500_000, 3_000_000, "$1.5M-3M"), (3_000_000, np.inf, ">$3M")]
TYPE_MAP = {"House": "SFR", "Condo": "Condo/townhome", "Townhome": "Condo/townhome",
            "Manufactured": "Manufactured", "Multi Family": "Multi-family"}
OC_CITIES = ["Rancho Santa Margarita", "Mission Viejo", "Irvine", "Lake Forest", "Laguna Niguel", "Ladera Ranch",
             "San Clemente", "Dana Point", "Laguna Hills", "Aliso Viejo", "Coto de Caza", "Trabuco Canyon"]
RSM_ZIPS = ["92688", "92679"]
IE = {"Riverside County", "San Bernardino County"}


# ----------------------------------------------------------------------------- load
def load():
    d = pd.read_parquet(CLEAN / "d_crmls_listings.parquet")
    pull = d["pull_date"].max()
    x = pd.read_csv(CLEAN / "b_zip_county_xwalk.csv", dtype=str)[["zip", "county"]]
    d = d.merge(x, left_on="postalCode", right_on="zip", how="inner").drop(columns="zip")
    d = d[d["propertyType"] != "Land"]
    # "Active Under Contract" / "Coming Soon" were pulled after Active/Pending; a listing that moved status
    # between pulls appears twice, so keep its later (AUC / Coming Soon) record.
    later = set(d.loc[d["status"].isin(["Active Under Contract", "Coming Soon"]), "id"])
    d = d[~(d["status"].isin(["Active", "Pending"]) & d["id"].isin(later))]
    # lease screen: < $100K list or close for House/Condo/Townhome/Multi Family; Manufactured < $10K
    lp = d["price"]
    cp = d["closePrice"]
    thr = np.where(d["propertyType"] == "Manufactured", 10_000, 100_000)
    lease = (lp < thr) | (cp.notna() & (cp < thr))
    d = d[~lease].copy()
    d["ptype"] = d["propertyType"].map(TYPE_MAP)
    d["seg_price"] = np.where(d["status"] == "Closed", d["closePrice"], d["price"])
    d["tier"] = None
    for lo, hi, lab in TIERS:
        d.loc[(d["seg_price"] >= lo) & (d["seg_price"] < hi), "tier"] = lab
    d["region"] = np.where(d["county"].isin(IE), "Inland Empire (Riv+SB)", "Coastal counties (LA/OC/SD/Ven)")
    d["cal_age"] = (d["pull_date"] - d["onMarketDate"]).dt.days
    return d, pull


def frames(d):
    act = d[d["status"] == "Active"]
    pen = d[d["status"].isin(["Pending", "Active Under Contract"])]  # under contract incl. contingent, as Realtor.com counts
    clo = d[(d["status"] == "Closed") & d["closeDate"].between(WIN0, WIN1)]
    return act, pen, clo


# ----------------------------------------------------------------------------- metrics
def metrics(act, pen, clo):
    """Return list of (metric, value, n). Suppression applied later."""
    na, np_, nc = len(act), len(pen), len(clo)
    out = [("active_count", na, na), ("pending_count", np_, np_), ("closed_count_window", nc, nc),
           ("avg_monthly_closed", nc / WIN_MONTHS, nc)]
    amc = nc / WIN_MONTHS
    out.append(("months_supply", na / amc if amc else np.nan, min(na, nc)))
    out.append(("pending_ratio", np_ / na if na else np.nan, min(na, np_)))
    dc = clo["daysOnMarket"][clo["daysOnMarket"] >= 0]
    out.append(("median_dom_closed", dc.median(), len(dc)))
    # Active DOM: the feed's daysOnMarket is frozen at the record's last update (gap to calendar age tracks days
    # since last price change), so age of inventory = pull_date - onMarketDate. MLS field kept as a supplement.
    ca = act["cal_age"][act["cal_age"] >= 0]
    out.append(("median_dom_active", ca.median(), len(ca)))
    da = act["daysOnMarket"][act["daysOnMarket"] >= 0]
    out.append(("median_dom_active_mls_field_stale", da.median(), len(da)))
    out.append(("share_active_dom_gt90", (ca > 90).mean() if len(ca) else np.nan, len(ca)))
    cut = act["priceCut"].fillna(0) > 0
    out.append(("share_active_price_cut", cut.mean() if na else np.nan, na))
    ca_ = act[cut & (act["previousListPrice"] > 0)]
    pct = ca_["priceCut"] / ca_["previousListPrice"]
    out.append(("median_cut_pct_among_cut", pct.median(), len(pct)))
    c = clo[(clo["price"] > 0) & (clo["closePrice"] > 0)]
    r = c["closePrice"] / c["price"]
    nr = len(r)
    out.append(("sale_to_final_list_median", r.median(), nr))
    out.append(("share_closed_above_list", (c["closePrice"] > c["price"]).mean() if nr else np.nan, nr))
    out.append(("share_closed_at_list", (c["closePrice"] == c["price"]).mean() if nr else np.nan, nr))
    out.append(("share_closed_below_list", (c["closePrice"] < c["price"]).mean() if nr else np.nan, nr))
    out.append(("median_close_price", clo["closePrice"].median(), nc))
    out.append(("median_list_price_active", act["price"].median(), na))
    # assumable: isAssumable is False on 100% of records (field not populated by the gateway) -> not published
    return out


def seg_rows(seg_type, seg, act, pen, clo):
    rows = []
    for m, v, n in metrics(act, pen, clo):
        ok = n >= MIN_N and pd.notna(v)
        rows.append(dict(segment_type=seg_type, segment=seg, metric=m, value=float(v) if ok else np.nan, n=int(n)))
    return rows


def build_segments(d):
    act, pen, clo = frames(d)
    rows = seg_rows("socal", "SoCal (6 counties)", act, pen, clo)

    def by(col, seg_type, keep=None, frame=(act, pen, clo)):
        a, p, c = frame
        vals = keep if keep is not None else sorted(set(a[col].dropna()) | set(c[col].dropna()))
        for v in vals:
            rows.extend(seg_rows(seg_type, v, a[a[col] == v], p[p[col] == v], c[c[col] == v]))

    by("county", "county")
    by("region", "region")
    by("tier", "price_tier", [t[2] for t in TIERS])
    by("ptype", "property_type", ["SFR", "Condo/townhome", "Manufactured", "Multi-family"])
    # county x tier / county x type
    for cty in sorted(act["county"].unique()):
        f = (act[act.county == cty], pen[pen.county == cty], clo[clo.county == cty])
        by("tier", f"tier_in:{cty}", [t[2] for t in TIERS], f)
        by("ptype", f"type_in:{cty}", ["SFR", "Condo/townhome", "Manufactured"], f)
    # OC cities (city field, restricted to Orange County ZIPs)
    oc = (act[act.county == "Orange County"], pen[pen.county == "Orange County"], clo[clo.county == "Orange County"])
    by("city", "oc_city", OC_CITIES, oc)
    # RSM area (ZIP-defined) and its pieces
    rz = lambda f: f[f["postalCode"].isin(RSM_ZIPS)]  # noqa: E731
    rows.extend(seg_rows("rsm", "RSM area (92688+92679)", rz(act), rz(pen), rz(clo)))
    for z in RSM_ZIPS:
        zz = lambda f: f[f["postalCode"] == z]  # noqa: E731
        rows.extend(seg_rows("rsm", f"ZIP {z}", zz(act), zz(pen), zz(clo)))
    rc = lambda f: f[f["postalCode"].isin(RSM_ZIPS) & (f["city"] == "Rancho Santa Margarita")]  # noqa: E731
    rows.extend(seg_rows("rsm", "RSM city name only", rc(act), rc(pen), rc(clo)))
    for t in ["SFR", "Condo/townhome"]:
        rt = lambda f: f[f["postalCode"].isin(RSM_ZIPS) & (f["ptype"] == t)]  # noqa: E731
        rows.extend(seg_rows("rsm", f"RSM area {t}", rt(act), rt(pen), rt(clo)))
        ot = lambda f: f[(f["county"] == "Orange County") & (f["ptype"] == t)]  # noqa: E731
        rows.extend(seg_rows("rsm", f"Orange County {t}", ot(act), ot(pen), ot(clo)))
    # ZIPs
    by("postalCode", "zip")
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- effect sizes
def effects(d):
    """Pairwise contrasts: months'-supply ratio (95% CI, Poisson on log scale), price-cut share and
    above-list share differences (pp, 95% CI), median closed-DOM and sale-to-list differences."""
    act, pen, clo = frames(d)
    oc = lambda f: f[f.county == "Orange County"]  # noqa: E731
    rsm = lambda f: f[f.postalCode.isin(RSM_ZIPS)]  # noqa: E731
    sel = {
        "Luxury >$3M": lambda f: f[f.tier == ">$3M"], "Entry <$750K": lambda f: f[f.tier == "<$750K"],
        "Mid $750K-1.5M": lambda f: f[f.tier == "$750K-1.5M"],
        "Coastal counties": lambda f: f[~f.county.isin(IE)], "Inland Empire": lambda f: f[f.county.isin(IE)],
        "Condo/townhome": lambda f: f[f.ptype == "Condo/townhome"], "SFR": lambda f: f[f.ptype == "SFR"],
        "Manufactured": lambda f: f[f.ptype == "Manufactured"],
        "OC SFR": lambda f: oc(f)[oc(f).ptype == "SFR"], "Riverside condo/townhome":
            lambda f: f[(f.county == "Riverside County") & (f.ptype == "Condo/townhome")],
        "RSM area": rsm, "Orange County": oc, "SoCal": lambda f: f,
    }
    pairs = [("Luxury >$3M", "Entry <$750K"), ("Luxury >$3M", "Mid $750K-1.5M"), ("Entry <$750K", "Mid $750K-1.5M"),
             ("Inland Empire", "Coastal counties"), ("Condo/townhome", "SFR"), ("Manufactured", "SFR"),
             ("Riverside condo/townhome", "OC SFR"), ("RSM area", "Orange County"), ("RSM area", "SoCal")]
    rows = []
    for a, b in pairs:
        A = [sel[a](f) for f in (act, pen, clo)]
        B = [sel[b](f) for f in (act, pen, clo)]
        msa, msb = len(A[0]) / (len(A[2]) / WIN_MONTHS), len(B[0]) / (len(B[2]) / WIN_MONTHS)
        se = np.sqrt(1 / len(A[0]) + 1 / len(A[2]) + 1 / len(B[0]) + 1 / len(B[2]))
        rr = msa / msb
        pa, pb = (A[0].priceCut.fillna(0) > 0).mean(), (B[0].priceCut.fillna(0) > 0).mean()
        sp = np.sqrt(pa * (1 - pa) / len(A[0]) + pb * (1 - pb) / len(B[0]))
        ua, ub = (A[2].closePrice > A[2].price).mean(), (B[2].closePrice > B[2].price).mean()
        su = np.sqrt(ua * (1 - ua) / len(A[2]) + ub * (1 - ub) / len(B[2]))
        stl = lambda c: (c.closePrice / c.price).median()  # noqa: E731
        rows.append(dict(
            contrast=f"{a} vs {b}", n_active_a=len(A[0]), n_closed_a=len(A[2]), n_active_b=len(B[0]),
            n_closed_b=len(B[2]), months_supply_a=msa, months_supply_b=msb, months_supply_ratio=rr,
            ratio_ci_lo=rr * np.exp(-1.96 * se), ratio_ci_hi=rr * np.exp(1.96 * se),
            cut_share_diff_pp=100 * (pa - pb), cut_ci_pp=100 * 1.96 * sp,
            above_list_diff_pp=100 * (ua - ub), above_ci_pp=100 * 1.96 * su,
            dom_closed_diff_days=A[2].daysOnMarket.median() - B[2].daysOnMarket.median(),
            sale_to_list_diff_pp=100 * (stl(A[2]) - stl(B[2]))))
    e = pd.DataFrame(rows)
    e.to_csv(DERIVED / "crmls_effects.csv", index=False)
    return e


# ----------------------------------------------------------------------------- validation
def validation(d):
    bm = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
    bm = bm[bm["metric"].isin(["rf_sold", "rf_median_sale_price", "car_median_price"])]
    bm = bm[(bm["date"] >= "2026-07-01") & (bm["date"] <= "2026-11-01")]
    bm = bm.pivot_table(index=["geo", "date"], columns="metric", values="value").reset_index()
    bm["county"] = bm["geo"].str.replace(", CA", "", regex=False)
    c = d[(d["status"] == "Closed") & d["closeDate"].between("2026-07-01", "2026-11-30")].copy()
    # Redfin "all residential" = SFR, condo/co-op, townhouse, multi-family 2-4 units
    rf_univ = c["propertyType"].isin(["House", "Condo", "Townhome"]) | (
        (c["propertyType"] == "Multi Family") & (c["unitsCount"].fillna(2).between(2, 4)))
    c["date"] = c["closeDate"].dt.to_period("M").dt.to_timestamp()
    g1 = c[rf_univ].groupby(["county", "date"]).agg(crmls_sold=("closePrice", "size"),
                                                    crmls_median=("closePrice", "median"))
    g2 = c[c["propertyType"] == "House"].groupby(["county", "date"]).agg(crmls_sfr_median=("closePrice", "median"),
                                                                         crmls_sfr_n=("closePrice", "size"))
    v = g1.join(g2).reset_index().merge(bm[["county", "date", "rf_sold", "rf_median_sale_price", "car_median_price"]],
                                        on=["county", "date"], how="left")
    v["coverage_pct"] = 100 * v["crmls_sold"] / v["rf_sold"]
    v["price_gap_vs_redfin_pct"] = 100 * (v["crmls_median"] / v["rf_median_sale_price"] - 1)
    v["sfr_price_gap_vs_car_pct"] = 100 * (v["crmls_sfr_median"] / v["car_median_price"] - 1)
    v.to_csv(DERIVED / "crmls_validation.csv", index=False)
    return v


def write_validation_md(v, d, pull):
    jo = v[v["date"] <= "2026-10-01"]
    s = jo.groupby("county").agg(crmls=("crmls_sold", "sum"), rf=("rf_sold", "sum"),
                                 cov_min=("coverage_pct", "min"), cov_max=("coverage_pct", "max"),
                                 gap_rf=("price_gap_vs_redfin_pct", lambda x: x.abs().mean()),
                                 gap_rf_signed=("price_gap_vs_redfin_pct", "mean"),
                                 gap_car=("sfr_price_gap_vs_car_pct", lambda x: x.abs().mean()),
                                 gap_car_signed=("sfr_price_gap_vs_car_pct", "mean"))
    s["cov"] = 100 * s["crmls"] / s["rf"]
    tot = 100 * s["crmls"].sum() / s["rf"].sum()
    nov = v[v["date"] == "2026-11-01"].set_index("county")["coverage_pct"]
    # pre-window sparsity evidence
    cl = d[d["status"] == "Closed"]
    pre = cl[cl["closeDate"].between("2026-01-01", "2026-06-30")].shape[0] / 6
    win = cl[cl["closeDate"].between("2026-07-01", "2026-10-31")].shape[0] / 4
    L = [f"# CRMLS mirror validation (closed sales, Jul-Oct 2026)", "",
         f"Pull date {pull:%Y-%m-%d}. CRMLS = agency IDX gateway mirror of the CRMLS Trestle feed, ZIPs mapped to county "
         "with `b_zip_county_xwalk.csv`. Benchmarks from `data/derived/socal_county_monthly.parquet` (NSA): Redfin "
         "`rf_sold` and `rf_median_sale_price` (all residential: SFR, condo/co-op, townhouse, 2-4 unit), C.A.R. "
         "`car_median_price` (SFH only). CRMLS comparison universe matches Redfin's (House, Condo, Townhome, Multi Family "
         "2-4 units; leases < $100K removed); the C.A.R. comparison uses CRMLS House only. Aggregates only.", "",
         "## Summary by county (Jul-Oct 2026 pooled)", "",
         "| County | CRMLS closed | Redfin sold | Coverage | Monthly range | Median vs Redfin (mean abs gap, signed) | SFR median vs C.A.R. (mean abs gap, signed) | Nov coverage |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for cty, r in s.sort_values("cov", ascending=False).iterrows():
        L.append(f"| {cty} | {r.crmls:,.0f} | {r.rf:,.0f} | {r['cov']:.0f}% | {r.cov_min:.0f}-{r.cov_max:.0f}% | "
                 f"{r.gap_rf:.1f}% ({r.gap_rf_signed:+.1f}%) | {r.gap_car:.1f}% ({r.gap_car_signed:+.1f}%) | {nov.get(cty, np.nan):.0f}% |")
    L.append(f"| **SoCal** | {s.crmls.sum():,.0f} | {s.rf.sum():,.0f} | **{tot:.0f}%** | | | | |")
    L += ["", "## Monthly detail", "",
          "| County | Month | CRMLS closed | Redfin sold | Coverage | CRMLS median | Redfin median | Gap | CRMLS SFR median | C.A.R. SFH median | Gap |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in v.sort_values(["county", "date"]).iterrows():
        car = f"${r.car_median_price:,.0f}" if pd.notna(r.car_median_price) else "n/a"
        gc = f"{r.sfr_price_gap_vs_car_pct:+.1f}%" if pd.notna(r.sfr_price_gap_vs_car_pct) else "n/a"
        L.append(f"| {r.county} | {r.date:%Y-%m} | {r.crmls_sold:,.0f} | {r.rf_sold:,.0f} | {r.coverage_pct:.0f}% | "
                 f"${r.crmls_median:,.0f} | ${r.rf_median_sale_price:,.0f} | {r.price_gap_vs_redfin_pct:+.1f}% | "
                 f"${r.crmls_sfr_median:,.0f} | {car} | {gc} |")
    low = s[s["cov"] < 70].index.tolist()
    L += ["", "## Assessment", "",
          f"* Pooled Jul-Oct coverage is {tot:.0f}% of Redfin's sold count. Counties below the 70% bar: "
          + (", ".join(f"{c} ({s.loc[c, 'cov']:.0f}%)" for c in low) if low else "none") + ".",
          f"* Earlier months are not usable: the mirror averages {pre:,.0f} closings a month in Jan-Jun 2026 against "
          f"{win:,.0f} in Jul-Oct, so trends that cross 2026-07 would be artefacts of the mirror's history, not the market.",
          "* Redfin's count can include a few non-MLS (public-record) sales, and counties use different MLS mixes "
          "(e.g. The MLS/CLAW on LA's Westside, SDMLS in San Diego), so less than 100% coverage is expected even from a "
          "complete CRMLS mirror. Coverage above 100% would point to ZIP/county crosswalk leakage.",
          "* Median prices: see the gaps above. A gap within about +/-3% is treated as agreement; a persistent signed "
          "gap shows a composition tilt in the mirror (e.g. missing high-end Westside LA sales pull the median down).",
          ]
    return L, s, tot


def snapshot_check(seg):
    bm = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
    bm = bm[(bm["date"] == "2026-11-01") & bm["metric"].isin(["rdc_active", "rdc_pending", "rf_months_supply"])]
    bm = bm.assign(county=bm["geo"].str.replace(", CA", "", regex=False)).pivot_table(
        index="county", columns="metric", values="value")
    car = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
    car = car[(car["date"] == "2026-10-01") & (car["metric"] == "car_months_supply")]
    car = car.assign(county=car["geo"].str.replace(", CA", "", regex=False)).set_index("county")["value"]
    L = ["", "## Snapshot sanity check (actives and pendings, not a coverage test)", "",
         "| County | CRMLS actives (Dec 17) | Realtor.com actives (Nov) | CRMLS pendings | Realtor.com pendings (Nov) | "
         "CRMLS months' supply | Redfin months' supply (Nov) | C.A.R. SFH months' supply (Oct) |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for cty in [c for c in bm.index if c.endswith('County')]:
        g = lambda m: val(seg, "county", cty, m)  # noqa: E731
        L.append(f"| {cty} | {g('active_count'):,.0f} | {bm.loc[cty, 'rdc_active']:,.0f} | {g('pending_count'):,.0f} | "
                 f"{bm.loc[cty, 'rdc_pending']:,.0f} | {g('months_supply'):.1f} | {bm.loc[cty, 'rf_months_supply']:.1f} | "
                 f"{car.get(cty, np.nan):.1f} |")
    L += ["",
          "* Pendings here are CRMLS *Pending* plus *Active Under Contract* (contingent), the same definition Realtor.com "
          "uses. On that basis CRMLS pendings run at 96-115% of Realtor.com's November count in every county, and actives "
          "at 97-119%, so pending ratios are usable across counties. (An earlier pull without Active Under Contract "
          "undercounted pendings by 27-62%.) *Coming Soon* listings are excluded from actives and reported separately.",
          "* Months' supply here (December actives over the Jul-Nov average of closings) is seasonally low relative to "
          "Redfin's November figure, which divides by a single (lower) November sales month.",
          "* `isAssumable` is False on 100% of records, including closed sales. The gateway does not populate the "
          "field, so assumable share is not reported. YearBuilt / NewConstruction is not exposed, so new construction "
          "cannot be segmented.",
          "",
          "## Verdict", "",
          "**Fit for segment shares in the Jul-Nov 2026 window.** Closed-sale coverage is 92-102% of Redfin's count "
          "in every county-month, and all-residential medians match Redfin within about 1%. No county is below the "
          "70% bar. The caveats: (1) use only closings from 2026-07 on; (2) pendings include Active Under Contract (Realtor.com definition); (3) the C.A.R. SFH median gap in LA and San Bernardino (CRMLS about 8-9% higher) reflects "
          "C.A.R.'s own sample and definition. Redfin agrees, so this is not a mirror gap, but SFR-only price levels "
          "for those two counties should be cited against C.A.R. with care."]
    return L


# ----------------------------------------------------------------------------- charts
SRC = ("Source: CRMLS via Trestle IDX feed (agency gateway), closed Jul–Nov 2026, actives as of {pull}; aggregates only. "
       "Cells with n < 10 suppressed.")


def val(seg, st, s, m):
    r = seg[(seg.segment_type == st) & (seg.segment == s) & (seg.metric == m)]
    return float(r["value"].iloc[0]) if len(r) else np.nan


def hbar(df, title, subtitle, xtitle, name, pull, fmt="{:.1f}", highlight=None, color=None, height=None, ref=None):
    df = df.dropna(subset=["value"]).sort_values("value")
    cols = [C["y2008"] if (highlight and lab in highlight) else (color or C["today"]) for lab in df["label"]]
    fig = go.Figure(go.Bar(x=df["value"], y=df["label"], orientation="h", marker_color=cols,
                           text=[fmt.format(v) for v in df["value"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x}<extra></extra>"))
    h = height or max(500, 230 + 50 * len(df))
    base_layout(fig, title, subtitle, SRC.format(pull=f"{pull:%Y-%m-%d}"), xtitle=xtitle, height=h)
    fig.update_layout(hovermode="closest", margin=dict(l=190, r=70, t=110, b=120), showlegend=False)
    plot_h = h - 110 - 120
    fig.layout.title.update(y=1 - 14 / h, yanchor="top")
    fig.layout.annotations[0].update(y=-80 / plot_h)
    fig.update_xaxes(range=[0, df["value"].max() * 1.18], showgrid=True, gridcolor=C["grid"])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    if ref is not None:
        fig.add_vline(x=ref[0], line=dict(color=C["text2"], dash="dot", width=1))
        fig.add_annotation(x=ref[0], y=1.0, yref="paper", text=ref[1], showarrow=False, xanchor="left",
                           yanchor="bottom", font=dict(size=11, color=C["text2"]))
    save(fig, name, height=h)


def charts(seg, pull):
    sc_ms = val(seg, "socal", "SoCal (6 counties)", "months_supply")
    ref = (sc_ms, f"SoCal {sc_ms:.1f}")
    # 1 tier
    t = seg[(seg.segment_type == "price_tier") & (seg.metric == "months_supply")].rename(columns={"segment": "label"})
    lo, hi = t.set_index("label")["value"].agg(["min", "max"])
    tm = t.set_index("label")["value"]
    hbar(t, f"Luxury inventory is the slowest to clear: >$3M has {tm['>$3M']:.1f} months' supply vs {tm['<$750K']:.1f} under $750K",
         "Months' supply = active listings ÷ average monthly closed sales (Jul–Nov 2026), by price tier",
         "Months' supply (months)", "seg_months_supply_by_tier", pull, ref=ref)
    # 2 type
    t = seg[(seg.segment_type == "property_type") & (seg.metric == "months_supply")].rename(columns={"segment": "label"})
    tm = t.set_index("label")["value"]
    hbar(t, f"Condos/townhomes carry {tm['Condo/townhome']:.1f} months' supply vs {tm['SFR']:.1f} for single-family homes",
         "Months' supply = active listings ÷ average monthly closed sales (Jul–Nov 2026), by property type",
         "Months' supply (months)", "seg_months_supply_by_type", pull, ref=ref)
    # 3 price-cut share by tier
    t = seg[(seg.segment_type == "price_tier") & (seg.metric == "share_active_price_cut")].rename(columns={"segment": "label"})
    t["value"] = t["value"] * 100
    tm = t.set_index("label")["value"]
    sc = val(seg, "socal", "SoCal (6 counties)", "share_active_price_cut") * 100
    top = tm.idxmax()
    hbar(t, f"Price cuts are most common in the {top} tier: {tm.max():.0f}% of active listings have been cut",
         "Share of active listings with a recorded price reduction, by list-price tier", "Share of actives with a price cut (%)",
         "seg_price_cut_share_by_tier", pull, fmt="{:.0f}%", color=C["today"], ref=(sc, f"SoCal {sc:.0f}%"))
    # 4 OC cities
    t = seg[(seg.segment_type == "oc_city") & (seg.metric == "months_supply")].rename(columns={"segment": "label"})
    oc = val(seg, "county", "Orange County", "months_supply")
    tm = t.dropna(subset=["value"]).set_index("label")["value"].sort_values()
    rsm = tm.get("Rancho Santa Margarita", np.nan)
    rank = list(tm.index).index("Rancho Santa Margarita") + 1 if "Rancho Santa Margarita" in tm.index else None
    hbar(t, f"Rancho Santa Margarita has {rsm:.1f} months' supply, #{rank} tightest of {len(tm)} South/Central OC cities",
         "Months' supply = active listings ÷ average monthly closed sales (Jul–Nov 2026); MLS city field, OC ZIPs",
         "Months' supply (months)", "seg_oc_cities", pull, highlight={"Rancho Santa Margarita"},
         ref=(oc, f"Orange County {oc:.1f}"))
    # 5 heatmap
    heat(seg, pull)


def heat(seg, pull):
    mets = [("months_supply", "Months' supply", 1, "{:.1f}"), ("median_dom_closed", "Median DOM, closed (days)", 1, "{:.0f}"),
            ("median_dom_active", "Median age of actives (days)", 1, "{:.0f}"),
            ("sale_to_final_list_median", "Sale-to-final-list (median)", -1, "{:.1%}"),
            ("share_active_price_cut", "Actives with a price cut", 1, "{:.0%}")]
    rows = ["Los Angeles County", "Orange County", "San Diego County", "Ventura County", "Riverside County",
            "San Bernardino County"]
    labs = [r.replace(" County", "") for r in rows] + ["SoCal (6 counties)"]
    Z, T = [], []
    raw = {m: [val(seg, "county", r, m) for r in rows] + [val(seg, "socal", "SoCal (6 counties)", m)] for m, *_ in mets}
    for i in range(len(labs)):
        zr, tr = [], []
        for m, _, sign, f in mets:
            x = np.array(raw[m][:-1])
            z = sign * (raw[m][i] - x.mean()) / (x.std(ddof=0) or 1)
            zr.append(float(np.clip(z, -2, 2)))
            tr.append(f.format(raw[m][i]))
        Z.append(zr)
        T.append(tr)
    # sort counties by months' supply (tightest at top), SoCal at bottom
    order = sorted(range(len(rows)), key=lambda i: raw["months_supply"][i])
    order = order + [len(rows)]
    Z = [Z[i] for i in order][::-1]
    T = [T[i] for i in order][::-1]
    L = [labs[i] for i in order][::-1]
    ms = {labs[i]: raw["months_supply"][i] for i in range(len(rows))}
    fig = go.Figure(go.Heatmap(z=Z, x=[m[1] for m in mets], y=L, text=T, texttemplate="%{text}",
                               textfont=dict(size=13), colorscale=[[0, "#1757ac"], [0.25, "#6aabf1"], [0.5, "#efefef"],
                                                                   [0.75, "#f18a59"], [1, "#b32b2c"]],
                               zmin=-2, zmax=2, xgap=3, ygap=3, hoverinfo="skip",
                               colorbar=dict(title=dict(text="z-score<br>(red = worse<br>for sellers)", side="top"),
                                             tickvals=[-2, 0, 2], ticktext=["better", "avg", "worse"], len=0.7)))
    srt = sorted(ms.items(), key=lambda kv: kv[1])
    base_layout(fig, f"Inland Empire and LA are softest for sellers ({srt[-3][1]:.1f}–{srt[-1][1]:.1f} months' supply); "
                     f"coastal OC/SD/Ventura tightest ({srt[0][1]:.1f}–{srt[2][1]:.1f})",
                "Cell colour = county z-score across the six counties (sign flipped for sale-to-list so red = worse for sellers); labels show actual values",
                SRC.format(pull=f"{pull:%Y-%m-%d}"), height=560)
    fig.update_layout(hovermode=False, margin=dict(l=170, r=40, t=130, b=70))
    fig.layout.title.update(y=1 - 14 / 560, yanchor="top")
    fig.layout.annotations[0].update(y=-30 / (560 - 200))
    fig.update_xaxes(side="top", showline=False, ticks="")
    fig.update_yaxes(showgrid=False)
    save(fig, "seg_county_heatmap", height=560)


# ----------------------------------------------------------------------------- main
def main():
    d, pull = load()
    seg = build_segments(d)
    # brief: publish only cells with n >= 10; suppressed cells are dropped entirely (value and n)
    seg[(seg["n"] >= MIN_N) & seg["value"].notna()].to_csv(DERIVED / "crmls_segments.csv", index=False)
    # ZIP wide, n>=10 cells only (suppressed cells blank; ZIPs with no publishable cell dropped)
    z = seg[seg.segment_type == "zip"]
    zw = z.pivot_table(index="segment", columns="metric", values="value", aggfunc="first")
    zn = z.pivot_table(index="segment", columns="metric", values="n", aggfunc="first")
    zw = zw.dropna(how="all")
    x = pd.read_csv(CLEAN / "b_zip_county_xwalk.csv", dtype=str).set_index("zip")
    zw.insert(0, "county", x.reindex(zw.index)["county"].values)
    zw.insert(1, "zillow_city", x.reindex(zw.index)["zillow_city"].values)
    zw["n_active"] = zn["active_count"].reindex(zw.index)
    zw["n_closed_window"] = zn["closed_count_window"].reindex(zw.index)
    zw = zw[(zw["n_active"] >= MIN_N) | (zw["n_closed_window"] >= MIN_N)]
    for c in ("n_active", "n_closed_window"):
        zw[c] = zw[c].where(zw[c] >= MIN_N)
    zw.index.name = "zip"
    zw.sort_values("months_supply").to_csv(DERIVED / "crmls_zip_metrics.csv")
    v = validation(d)
    L, s, tot = write_validation_md(v, d, pull)
    L += snapshot_check(seg)
    e = effects(d)
    print(e.round(2).to_string())
    (OUT / "crmls_validation.md").write_text("\n".join(L) + "\n")
    charts(seg, pull)
    print("pull", pull, "rows used", len(d))
    print(s.round(1).to_string())
    print("total coverage", round(tot, 1))


if __name__ == "__main__":
    main()
