"""Phase 5 charts (core analysis). Each chart: takeaway title, units, source/date footnote, PNG + interactive HTML.
Line style convention: solid = published, dashed = model estimate (backcast/proxy), shaded band = 80% prediction interval."""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common import C, CLEAN, DERIVED, SEQ_BLUE, base_layout, save, shade_recessions

warnings.filterwarnings("ignore")
ACC = "Accessed 2026-12-16/17"
nat = pd.read_parquet(DERIVED / "national_monthly.parquet")
soc = pd.read_parquet(DERIVED / "socal_county_monthly.parquet")
rec = nat["usrec"].dropna()
made = []


def legend_bottom(fig, legend_y=-0.09, source_y=-0.17, b=170):
    """For small-multiple charts: move legend below the plot (avoids subplot-title collisions) and push the source note down."""
    fig.update_layout(legend=dict(orientation="h", y=legend_y, yanchor="top", x=0), margin=dict(b=b, t=110))
    for a in fig.layout.annotations:
        if a.text and a.text.startswith("Source"):
            a.update(y=source_y)


def soc_s(metric, geo):
    return soc[(soc.metric == metric) & (soc.geo == geo)].set_index("date")["value"].sort_index().asfreq("MS")


def band(fig, x, lo, hi, color, name, row=None, col=None, showlegend=True):
    kw = dict(row=row, col=col) if row else {}
    fig.add_trace(go.Scatter(x=list(x) + list(x[::-1]), y=list(hi) + list(lo[::-1]), fill="toself", fillcolor=color,
                             line=dict(width=0), hoverinfo="skip", name=name, showlegend=showlegend), **kw)


def rgba(hexc, a):
    h = hexc.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


# ---------- 1. Redfin gap extended back (US) ----------
fig = go.Figure()
p = {f: pd.read_csv(DERIVED / f"backcast_gap_national_newhome_{f}.csv", index_col=0, parse_dates=True) for f in ("log", "linear", "inverse")}
ens = pd.concat({f: d["mean"] for f, d in p.items()}, axis=1).mean(axis=1).loc["2000":]
lo = pd.concat({f: d["lo80"] for f, d in p.items()}, axis=1).min(axis=1).loc["2000":]
hi = pd.concat({f: d["hi80"] for f, d in p.items()}, axis=1).max(axis=1).loc["2000":]
fig.add_vrect(x0="2007-07-01", x1="2011-12-31", fillcolor=rgba(C["y2008"], 0.08), line_width=0, layer="below",
              annotation_text="2008 window", annotation_position="top left", annotation_font_color=C["y2008"])
b = ens.loc[:"2012-12"]
band(fig, b.index, lo.loc[b.index].values, hi.loc[b.index].values, rgba(C["y2008"], 0.18), "80% band (new-home proxy)")
fig.add_trace(go.Scatter(x=b.index, y=b.values, line=dict(color=C["y2008"], dash="dash", width=2), name="Backcast 2000–2012, Census new-home supply proxy (R² 0.25)"))
_nbp = DERIVED / "backcast_gap_national.csv"
if _nbp.exists():  # existing-home proxy: NAR months' supply bridged to Redfin months' supply (extrapolated)
    nbk = pd.read_csv(_nbp, index_col=0, parse_dates=True).loc["2006":"2012"].dropna(subset=["mean"])
    band(fig, nbk.index, nbk["lo80"].values, nbk["hi80"].values, rgba(C["third"], 0.13), "80% band (existing-home proxy)")
    fig.add_trace(go.Scatter(x=nbk.index, y=nbk["mean"], line=dict(color=C["third"], dash="dash", width=2),
                             name="Backcast 2006–2012, NAR existing-home supply proxy (extrapolated)"))
f2 = ens.loc["2013":]
fig.add_trace(go.Scatter(x=f2.index, y=f2.values, line=dict(color=C["text2"], dash="dot", width=1.5), name="What supply fundamentals imply, 2013–2026 (model)"))
g = nat["rf_gap"].dropna()
fig.add_trace(go.Scatter(x=g.index, y=g.values, line=dict(color=C["today"], width=2.5), name="Published: Redfin % more sellers than buyers (SA)"))
fig.add_vline(x="2013-01-01", line=dict(color=C["text2"], width=1, dash="dot"))
fig.add_annotation(x="2013-01-01", y=95, text="Redfin series starts 2013", showarrow=False, xanchor="left", font=dict(size=11, color=C["text2"]))
fig.add_annotation(x=g.index[-1], y=g.iloc[-1], text=f"Nov 2026: {g.iloc[-1]:.1f}%", showarrow=True, ax=-60, ay=-25, font=dict(color=C["today"]))
fig.add_hline(y=0, line=dict(color="#999", width=1))
fig.update_yaxes(range=[-45, 150])
base_layout(fig, "Today's gap is a 2013+ record; 2008 estimates run from half of today's level (new homes) to about the same (existing homes)",
            "National. Published 2013–2026 (solid) vs two proxy backcasts (dashed, estimates). Indicative only: the existing-home proxy is extrapolated.",
            f"Sources: Redfin Data Center buyers & sellers (country, SA); Census New Residential Sales; NAR months' supply (releases, quoted; FRED).<br>Backcast = ensemble of log/linear/inverse fits on 2013–2026; 80% band = envelope. {ACC}.",
            ytitle="% more sellers than buyers", height=620)
legend_bottom(fig, legend_y=-0.08, source_y=-0.30, b=210)
made.append(save(fig, "redfin_extended_us"))

# ---------- 1b. SoCal metros extended back ----------
mb = pd.read_csv(DERIVED / "backcast_gap_socal_metros_by_form.csv", index_col=0, parse_dates=True)
metros = ["Anaheim, CA metro area", "Los Angeles, CA metro area", "San Diego, CA metro area", "Riverside, CA metro area"]
labels = {"Anaheim, CA metro area": "Orange County (Anaheim metro)", "Los Angeles, CA metro area": "Los Angeles metro",
          "San Diego, CA metro area": "San Diego metro", "Riverside, CA metro area": "Inland Empire (Riverside metro)"}
fig = make_subplots(rows=2, cols=2, subplot_titles=[labels[m] for m in metros], shared_yaxes=True, vertical_spacing=0.14, horizontal_spacing=0.05)
for i, m in enumerate(metros):
    r, c = i // 2 + 1, i % 2 + 1
    inv = mb[(mb.metro == m) & (mb.form == "inverse")].loc[:"2015-12"].dropna(subset=["mean"])
    lg = mb[(mb.metro == m) & (mb.form == "log")].loc[:"2015-12"].dropna(subset=["mean"])
    fig.add_vrect(x0="2007-07-01", x1="2011-12-31", fillcolor=rgba(C["y2008"], 0.08), line_width=0, layer="below", row=r, col=c)
    band(fig, inv.index, inv["lo80"].values, inv["hi80"].values, rgba(C["y2008"], 0.18), "80% band (conservative model)", r, c, showlegend=i == 0)
    fig.add_trace(go.Scatter(x=inv.index, y=inv["mean"], line=dict(color=C["y2008"], dash="dash", width=2), name="Backcast, conservative (saturating) model",
                             showlegend=i == 0), row=r, col=c)
    fig.add_trace(go.Scatter(x=lg.index, y=lg["mean"].clip(upper=250), line=dict(color=C["s7"], dash="dot", width=1.2), name="Backcast, log model (capped at 250 for display)",
                             showlegend=i == 0), row=r, col=c)
    bsd = pd.read_parquet(CLEAN / "b_redfin_buyers_sellers.parquet")
    gp = bsd[(bsd.geo == m) & (bsd.series == "rf_bs_seller_buyer_pct_difference")].set_index("date")["value"].sort_index()
    fig.add_trace(go.Scatter(x=gp.index, y=gp.values, line=dict(color=C["today"], width=2.2), name="Published (Redfin, 2016+)", showlegend=i == 0), row=r, col=c)
    fig.add_hline(y=0, line=dict(color="#999", width=1), row=r, col=c)
fig.update_yaxes(range=[-60, 260], title_text="% more sellers than buyers", col=1)
fig.update_xaxes(range=["1990-01-01", "2027-01-01"])
base_layout(fig, "Today's SoCal records sit inside the 2007–08 range implied by C.A.R. inventory; like-for-like, 2008 was 2–4× worse",
            "Dashed = estimate from C.A.R. county months' supply (Unsold Inventory Index); solid = Redfin published. 2008 window shaded.",
            f"Sources: Redfin Data Center (metro buyers & sellers, NSA, 2016+); C.A.R. Unsold Inventory Index by county (1990+). Model: metro gap ~ f(UII) + month effects, fit 2016–2026. {ACC}.",
            height=760)
legend_bottom(fig, source_y=-0.18, b=190)
made.append(save(fig, "redfin_extended_socal", height=760))

# ---------- 2. SAI ----------
sai = pd.read_parquet(DERIVED / "sai_national.parquet")
fig = go.Figure()
shade_recessions(fig, rec.loc["1991":])
fig.add_trace(go.Scatter(x=sai.index, y=sai["sai_pca"], line=dict(color=C["third"], width=1.3), name="SAI, PCA weights"))
fig.add_trace(go.Scatter(x=sai.index, y=sai["sai_equal_with_distress"], line=dict(color=C["s7"], width=1.3, dash="dot"), name="SAI + distress lens"))
fig.add_trace(go.Scatter(x=sai.index, y=sai["sai_equal"], line=dict(color=C["today"], width=2.6), name="SAI, equal weights (headline)"))
fig.add_hline(y=0, line=dict(color="#999", width=1))
for x, t, y in (("2008-10-01", "2008: record low", -1.9), ("2020-04-01", "COVID", 0.9), ("2022-06-01", "2022 rate shock", 1.7)):
    fig.add_annotation(x=x, y=y, text=t, showarrow=False, font=dict(size=11, color=C["text2"]))
last = sai["sai_equal"].dropna()
fig.add_annotation(x=last.index[-1], y=last.iloc[-1], text=f"Oct 2026: {last.iloc[-1]:.2f}", ax=-40, ay=40, font=dict(color=C["today"]))
base_layout(fig, "Seller conditions are below average, but nowhere near the 2008–09 trough",
            "Seller Advantage Index (US), z-score units; higher = better for sellers. Lenses: supply/demand, speed/liquidity, pricing, affordability. Grey = NBER recessions.",
            f"Sources: Census NRS & HVS, S&P CoreLogic Case-Shiller, Freddie Mac PMMS, BLS CPI & earnings, Fed Board delinquency (distress lens), via FRED. Derived index. {ACC}.",
            ytitle="SAI (standard deviations)", height=540)
made.append(save(fig, "sai_us"))

ss = pd.read_parquet(DERIVED / "sai_socal.parquet")
fig = go.Figure()
pal = [C["today"], C["y2008"], C["third"], C["s4"], C["s5"], C["s7"]]
for i, g in enumerate(["Orange County, CA", "Los Angeles County, CA", "San Diego County, CA", "Riverside County, CA", "San Bernardino County, CA", "Ventura County, CA"]):
    d = ss[ss.geo == g].set_index("date")["sai_equal"].rolling(3).mean()
    fig.add_trace(go.Scatter(x=d.index, y=d.values, name=g.replace(", CA", ""), line=dict(color=pal[i], width=2.4 if i == 0 else 1.4)))
shade_recessions(fig, rec.loc["1992":])
fig.add_hline(y=0, line=dict(color="#999", width=1))
base_layout(fig, "Every SoCal county sits well above its 1990s and 2008 lows; the Inland Empire is softest",
            "Seller Advantage Index by county (3-mo avg), z-score units; higher = better for sellers.",
            f"Sources: C.A.R. county UII, DOM, sales YoY, median price, HAI; BLS CPI; Freddie Mac PMMS. Derived index. {ACC}.",
            ytitle="SAI (standard deviations)", height=540)
made.append(save(fig, "sai_socal"))

# ---------- 3. Event study small multiples ----------
ev = pd.read_csv(DERIVED / "event_study.csv")
us = ev[ev.geo == "United States"]
mets = [("real_price_index", "Real home price (peak = 100)"), ("nh_months_supply", "New-home months' supply"),
        ("nh_sales_index", "New-home sales (peak = 100)"), ("unrate", "Unemployment rate, %"),
        ("dlq_90plus_banks", "Bank SFR mortgage delinquency, %"), ("sai_equal", "Seller Advantage Index")]
fig = make_subplots(rows=2, cols=3, subplot_titles=[m[1] for m in mets], vertical_spacing=0.16, horizontal_spacing=0.06)
for i, (m, t) in enumerate(mets):
    r, c = i // 3 + 1, i % 3 + 1
    for cyc, col in (("2006 cycle", C["y2008"]), ("2022 cycle", C["today"])):
        d = us[(us.metric == m) & (us.cycle == cyc)]
        fig.add_trace(go.Scatter(x=d.month, y=d.value, line=dict(color=col, width=2.2), name=f"{cyc} (peak {d.peak.iloc[0][:7]})", showlegend=i == 0), row=r, col=c)
    fig.add_vline(x=0, line=dict(color="#aaa", width=1, dash="dot"), row=r, col=c)
fig.update_xaxes(title_text="Months from real-price peak", row=2)
base_layout(fig, "Four-plus years after the peak, today's cycle looks nothing like 2006–2011 on prices, jobs or credit",
            "US, aligned at the CPI-deflated Case-Shiller peak (Mar 2006 vs May 2022). Orange = 2006 cycle; blue = 2022 cycle.",
            f"Sources: S&P CoreLogic Case-Shiller, Census NRS, BLS, Federal Reserve Board via FRED; derived SAI. {ACC}.", height=700)
legend_bottom(fig)
made.append(save(fig, "event_study_us", height=700))

counties = ["Orange County, CA", "Los Angeles County, CA", "San Diego County, CA", "Riverside County, CA", "San Bernardino County, CA", "Ventura County, CA"]
fig = make_subplots(rows=2, cols=3, subplot_titles=[c.replace(", CA", "") for c in counties], shared_yaxes=True, vertical_spacing=0.16, horizontal_spacing=0.04)
for i, g in enumerate(counties):
    r, c = i // 3 + 1, i % 3 + 1
    for cyc, col in (("1990 cycle", C["third"]), ("2006 cycle", C["y2008"]), ("2022 cycle", C["today"])):
        d = ev[(ev.geo == g) & (ev.metric == "real_median_index") & (ev.cycle == cyc)]
        if len(d):
            fig.add_trace(go.Scatter(x=d.month, y=d.value, line=dict(color=col, width=2), name=cyc, showlegend=i == 0), row=r, col=c)
fig.update_xaxes(title_text="Months from real-price peak", row=2)
fig.update_yaxes(title_text="Real median price (peak = 100)", col=1)
base_layout(fig, "SoCal real prices have slipped 5–15% from peak, versus 40–60% in the 2006 bust and 15–40% in the 1990s",
            "C.A.R. median single-family price (3-mo avg, CPI-deflated), indexed to each cycle's peak.",
            f"Sources: C.A.R. monthly median prices by county; BLS CPI-U (US). {ACC}.", height=700)
legend_bottom(fig)
made.append(save(fig, "event_study_socal_price", height=700))

fig = make_subplots(rows=2, cols=3, subplot_titles=[c.replace(", CA", "") for c in counties], shared_yaxes=True, vertical_spacing=0.16, horizontal_spacing=0.04)
for i, g in enumerate(counties):
    r, c = i // 3 + 1, i % 3 + 1
    for cyc, col in (("1990 cycle", C["third"]), ("2006 cycle", C["y2008"]), ("2022 cycle", C["today"])):
        d = ev[(ev.geo == g) & (ev.metric == "uii") & (ev.cycle == cyc)]
        if len(d) and d.value.notna().any():
            fig.add_trace(go.Scatter(x=d.month, y=d.value, line=dict(color=col, width=2), name=cyc, showlegend=i == 0), row=r, col=c)
fig.update_xaxes(title_text="Months from real-price peak", row=2)
fig.update_yaxes(title_text="Months' supply (UII)", col=1)
base_layout(fig, "SoCal inventory today is 3–5 months; past busts ran 9–24 months",
            "C.A.R. Unsold Inventory Index (3-mo avg) aligned at each cycle's real-price peak.",
            f"Source: C.A.R. Unsold Inventory Index by county (LA/Ventura 1990+, OC/SD 1992+, Riverside 1997+, San Bernardino 1998+). {ACC}.", height=700)
legend_bottom(fig)
made.append(save(fig, "event_study_socal_inventory", height=700))

# ---------- 4. Rates vs sales (stacked panels, no dual axis) ----------
fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                    subplot_titles=["30-year fixed mortgage rate, %", "California existing single-family sales, SAAR (thousands)", "US new-home sales, SAAR (thousands)"])
m30 = nat["mort30"].loc["1979":]
fig.add_trace(go.Scatter(x=m30.index, y=m30, line=dict(color=C["text"], width=1.8), name="30-yr rate", showlegend=False), row=1, col=1)
cs = soc_s("car_sales_saar", "California").loc["1979":]
fig.add_trace(go.Scatter(x=cs.index, y=cs / 1000, line=dict(color=C["today"], width=1.8), name="CA sales", showlegend=False), row=2, col=1)
nh = nat["nh_sales_saar"].loc["1979":]
fig.add_trace(go.Scatter(x=nh.index, y=nh, line=dict(color=C["third"], width=1.8), name="US new-home sales", showlegend=False), row=3, col=1)
for rr in (1, 2, 3):
    shade_recessions(fig, rec.loc["1979":], row=rr, col=1)
fig.add_annotation(x="2023-10-01", y=7.6, text="2023: 7.6%", row=1, col=1, ax=0, ay=-25)
fig.add_annotation(x="1981-10-01", y=18.4, text="1981: 18.4%", row=1, col=1, ax=40, ay=0)
base_layout(fig, "Rates doubled in 2022 and California sales fell to levels last seen in 2007–08, without a price collapse",
            "Stacked panels, shared time axis. Grey = NBER recessions.",
            f"Sources: Freddie Mac PMMS; C.A.R. existing SFR sales (SAAR); Census New Residential Sales. {ACC}.", height=820)
made.append(save(fig, "rates_vs_sales", height=820))

# ---------- 5. Lock-in distribution ----------
lk = pd.read_csv(DERIVED / "lockin_distribution.csv", index_col=0, parse_dates=True)
fig = go.Figure()
for col, lab, clr in (("nmdb_rate_lt3", "< 3%", SEQ_BLUE[6]), ("nmdb_rate_3_4", "3–4%", SEQ_BLUE[4]), ("nmdb_rate_4_5", "4–5%", SEQ_BLUE[2]),
                      ("nmdb_rate_5_6", "5–6%", C["s4"]), ("nmdb_rate_ge6", "≥ 6%", C["y2008"])):
    fig.add_trace(go.Scatter(x=lk.index, y=lk[col], stackgroup="one", name=lab, line=dict(width=0.5, color=clr), fillcolor=clr))
lat = lk.iloc[-1]
fig.add_annotation(x=lk.index[-1], y=50, text=f"{lat['nmdb_rate_lt3']+lat['nmdb_rate_3_4']+lat['nmdb_rate_4_5']:.0f}% of mortgages<br>still below 5%<br>(peak 85% in 2022Q1)",
                   showarrow=False, xanchor="right", font=dict(color="white", size=12))
base_layout(fig, "Two in three mortgages are still locked below 5%, though the lock-in is slowly easing",
            "Share of outstanding US first-lien mortgages by interest rate, %. Market rate in Dec 2026: 7.2% (PMMS).",
            f"Source: FHFA/CFPB National Mortgage Database (quarterly, through 2026Q2); Freddie Mac PMMS. {ACC}.", ytitle="% of outstanding mortgages", height=520)
fig.update_yaxes(range=[0, 100])
made.append(save(fig, "lockin_distribution"))

# ---------- 6. Real vs nominal price + drawdown ----------
cs_n = nat["cs_nat_sa"].dropna()
cs_r = nat["real_cs_nat"].dropna()
pk = cs_r.loc["2004":"2008"].idxmax()
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.62, 0.38],
                    subplot_titles=["Case-Shiller National, indexed to 2006 peak = 100", "Real drawdown from prior peak, %"])
fig.add_trace(go.Scatter(x=cs_n.index, y=cs_n / cs_n.loc[pk] * 100, name="Nominal", line=dict(color=C["text2"], width=1.6)), row=1, col=1)
fig.add_trace(go.Scatter(x=cs_r.index, y=cs_r / cs_r.loc[pk] * 100, name="Real (CPI-deflated)", line=dict(color=C["today"], width=2.4)), row=1, col=1)
dd = (cs_r / cs_r.cummax() - 1) * 100
fig.add_trace(go.Scatter(x=dd.index, y=dd, fill="tozeroy", line=dict(color=C["y2008"], width=1), fillcolor=rgba(C["y2008"], 0.3), name="Real drawdown"), row=2, col=1)
for rr in (1, 2):
    shade_recessions(fig, rec.loc["1987":], row=rr, col=1)
fig.add_annotation(x=dd.idxmin(), y=dd.min(), text=f"{dd.min():.0f}% ({dd.idxmin():%Y})", row=2, col=1, ax=40, ay=10)
fig.add_annotation(x=dd.index[-1], y=dd.iloc[-1], text=f"{dd.iloc[-1]:.1f}% (Sep 2026)", row=2, col=1, ax=-60, ay=25)
base_layout(fig, "US real home prices are down about 5% from the 2022 peak; the 2006–12 bust took them down 35%",
            "Nominal prices are still rising slowly; inflation is doing the correcting.",
            f"Sources: S&P CoreLogic Case-Shiller US National Index (SA), BLS CPI-U, via FRED. {ACC}.", height=700)
legend_bottom(fig)
made.append(save(fig, "price_real_nominal_drawdown", height=700))

# ---------- 7. SoCal heat map (county × year UII) ----------
geos = ["Ventura County, CA", "San Bernardino County, CA", "Riverside County, CA", "San Diego County, CA", "Orange County, CA", "Los Angeles County, CA"]
hm = pd.DataFrame({g.replace(", CA", ""): soc_s("car_months_supply", g).groupby(lambda d: d.year).mean() for g in geos}).loc[1990:2026].T
fig = go.Figure(go.Heatmap(z=hm.values, x=hm.columns, y=hm.index, colorscale=[[0, "#f7fbff"], [0.15, SEQ_BLUE[1]], [0.35, SEQ_BLUE[3]], [0.6, SEQ_BLUE[5]], [1, SEQ_BLUE[6]]],
                           zmin=0, zmax=20, colorbar=dict(title="Months"), hovertemplate="%{y} %{x}: %{z:.1f} months<extra></extra>",
                           text=np.where(np.isnan(hm.values), "", np.round(hm.values, 0).astype("float").astype(str)), texttemplate="%{z:.0f}", textfont=dict(size=9)))
base_layout(fig, "SoCal months' supply: 2026 (3–5 months) is soft by recent standards but far from the 1990s and 2007–08 gluts",
            "Annual average of C.A.R. Unsold Inventory Index (months' supply, NSA) by county; 2026 = Jan–Oct. Blank = no data.",
            f"Source: C.A.R. Housing Market Reports (historical UII). {ACC}.", height=430)
fig.update_xaxes(dtick=2)
made.append(save(fig, "socal_uii_heatmap", height=430))

# ---------- 8. Distress then vs now ----------
sc = pd.read_csv(DERIVED / "scorecard_national.csv")
q = pd.read_csv(CLEAN.parent / "raw" / "redfin" / "quoted_figures.csv") if False else None
rows = []
for met, lab in (("Mortgages 90+ days delinquent", "90+ days delinquent (NMDB, % of loans)"), ("Mortgages in foreclosure", "In foreclosure (NMDB, % of loans)"),
                 ("New foreclosures", "New foreclosures (NY Fed, thousands/qtr)"), ("SFR mortgage delinquency at banks", "Bank SFR delinquency (Fed Board, %)")):
    r = sc[sc.metric.str.startswith(met)].iloc[0]
    rows.append((lab, r["w2008_value"], r["today_value"], "derived"))
rows.append(("Underwater mortgages (Cotality, %)", 26.0, 2.1, "quoted"))
fig = make_subplots(rows=1, cols=len(rows), subplot_titles=[r[0] for r in rows], horizontal_spacing=0.05)
for i, (lab, then, now, kind) in enumerate(rows):
    fig.add_trace(go.Bar(x=["2008–11 peak", "Latest"], y=[then, now], marker_color=[C["y2008"], C["today"]], text=[f"{then:,.1f}", f"{now:,.1f}"],
                         textposition="outside", showlegend=False, cliponaxis=False), row=1, col=i + 1)
    fig.update_yaxes(showticklabels=False, range=[0, then * 1.2], row=1, col=i + 1)
fig.update_annotations(font_size=11)
base_layout(fig, "Distress is a fraction of 2008 levels on every measure: forced selling isn't driving this market",
            "Worst 3-month average in 2007-07..2011-12 vs latest 3 months. Underwater share = published figures quoted from Cotality (2009 peak vs Q2 2026), not recomputed.",
            f"Sources: FHFA/CFPB NMDB; NY Fed Consumer Credit Panel/Equifax; Federal Reserve Board; Cotality (quoted). {ACC}.", height=470)
fig.update_layout(margin=dict(t=150), title_y=0.95)
made.append(save(fig, "distress_then_vs_now", height=470))

# ---------- 9. Buyers vs sellers decomposition ----------
dec = pd.read_csv(DERIVED / "buyers_sellers_decomposition.csv")
d = dec[dec.comparison == "vs 2017-19 same month"].copy()
d["lab"] = d.geo.map({**labels, "United States": "United States"})
fig = go.Figure()
fig.add_trace(go.Bar(y=d.lab, x=d.sellers_chg_pct, orientation="h", name="Sellers (active listings)", marker_color=C["y2008"],
                     text=[f"{v:+.0f}%" for v in d.sellers_chg_pct], textposition="outside"))
fig.add_trace(go.Bar(y=d.lab, x=d.buyers_chg_pct, orientation="h", name="Buyers (Redfin estimate)", marker_color=C["today"],
                     text=[f"{v:+.0f}%" for v in d.buyers_chg_pct], textposition="outside"))
fig.add_vline(x=0, line=dict(color="#999", width=1))
base_layout(fig, "The record gap comes from missing buyers, not a flood of sellers",
            "Change from the Nov 2017–19 average to Nov 2026, %. Sellers are flat to down everywhere; buyers are down 38–46%.",
            f"Source: Redfin Data Center, buyers & sellers (US SA; metros NSA). Buyers are Redfin's model estimate. {ACC}.",
            xtitle="% change vs Nov 2017–19 average", height=470)
fig.update_layout(barmode="group", margin=dict(l=220))
fig.update_xaxes(range=[-60, 20])
made.append(save(fig, "buyers_sellers_decomposition", height=470))

# ---------- 10. Scorecard table ----------
v = json.loads((DERIVED / "scorecard_verdicts.json").read_text())
scs = pd.read_csv(DERIVED / "scorecard_socal.csv")
oc = scs[scs.geo == "Orange County, CA"]
def fmt(x):
    if pd.isna(x):
        return ""
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:,.1f}"


tab = []
for df, geo in ((sc, "US"), (oc, "OC")):
    for _, r in df[df.counts_toward_verdict].iterrows():
        tab.append([geo, r.dimension, r.metric.split(" (pre-registered)")[0].replace(", CA metro area", "")[:95],
                    fmt(r.get("today_value")), fmt(r.get("w2008_value")),
                    str(r.status).split(";")[0]])
t = pd.DataFrame(tab, columns=["Geo", "Dimension", "Metric", "Today (3-mo)", "2008 window (worst 3-mo)", "Result"])
fill = [["#fde8e8" if "worse" in s else ("#eef5ff" if "better" in s else "#f4f4f4") for s in t["Result"]]]
fig = go.Figure(go.Table(columnwidth=[40, 100, 330, 70, 90, 190],
                         header=dict(values=[f"<b>{c}</b>" for c in t.columns], fill_color="#e9eef5", align="left", font=dict(size=11)),
                         cells=dict(values=[t[c] for c in t.columns], align="left", font=dict(size=10), height=22,
                                    fill_color=[["white"] * len(t)] * 5 + fill)))
base_layout(fig, f"Pre-registered test: US '{v['national']['verdict']}' (on the Redfin gap only); Orange County '{v['socal']['Orange County, CA']['verdict']}'",
            "Red = worse for sellers today than the worst 2008-window reading; blue = better; grey = no 2008 data. Rules fixed in 00_premortem.md before analysis.",
            f"Sources: see sources_log.csv. Derived. {ACC}.", height=260 + 25 * len(t))
made.append(save(fig, "scorecard_table", height=260 + 25 * len(t)))

print("\n".join(str(m) for m in made))
