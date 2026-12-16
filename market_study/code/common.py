"""Shared helpers: paths, panel loading, palette, chart export."""
from __future__ import annotations

import glob
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "output"
CHARTS = OUT / "charts"
DERIVED = ROOT / "data" / "derived"
for p in (CHARTS, DERIVED):
    p.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("BROWSER_PATH", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")

# Validated reference palette (dataviz skill, references/palette.md), light mode
C = {
    "today": "#257de0",   # slot 1 blue  -> 2022-26 / current
    "y2008": "#f47230",   # slot 2 orange -> 2006-12
    "third": "#00b894",   # slot 3 aqua -> third series (e.g. 1980s / long-run)
    "s4": "#f2a600", "s5": "#ee7fac", "s6": "#008a17", "s7": "#6a4ce2", "s8": "#ec4647",
    "text": "#191919", "text2": "#666666", "grid": "#e6e6e6", "rec": "rgba(120,120,120,0.13)",
    "good": "#0aac23", "warn": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d",
    "div_neg": "#2370cd", "div_mid": "#efefef", "div_pos": "#dc3c3d",
}
SEQ_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = [[0, "#1757ac"], [0.25, "#6aabf1"], [0.5, "#efefef"], [0.75, "#f18a59"], [1, "#b32b2c"]]

FONT = "Inter, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"


def load_panel(prefixes=("a", "b", "c")) -> pd.DataFrame:
    """Concatenate every tidy long-format parquet in data/clean with the given prefixes."""
    frames = []
    for pre in prefixes:
        for f in sorted(glob.glob(str(CLEAN / f"{pre}_*.parquet"))):
            df = pd.read_parquet(f)
            df["file"] = Path(f).name
            frames.append(df)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    return df


def series(panel, name, geo=None, freq=None, source=None) -> pd.Series:
    m = panel["series"] == name
    if geo is not None:
        m &= panel["geo"] == geo
    if freq is not None:
        m &= panel["freq"] == freq
    if source is not None:
        m &= panel["source"] == source
    s = panel.loc[m].drop_duplicates("date", keep="last").set_index("date")["value"].sort_index()
    s.name = name
    return s


def base_layout(fig, title, subtitle=None, source=None, ytitle=None, xtitle=None, height=520):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{C['text2']}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(
        title=dict(text=t, x=0.01, xanchor="left", y=0.97, font=dict(size=18, color=C["text"])),
        font=dict(family=FONT, size=12, color=C["text"]),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        height=height, margin=dict(l=70, r=40, t=95, b=95),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0.0, xanchor="left", bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#bbbbbb", ticks="outside", tickcolor="#bbbbbb", title=xtitle)
    fig.update_yaxes(gridcolor=C["grid"], zeroline=False, title=ytitle)
    if source:
        fig.add_annotation(text=source, xref="paper", yref="paper", x=0, y=-0.2, xanchor="left", yanchor="top",
                           showarrow=False, font=dict(size=10, color=C["text2"]), align="left")
    return fig


def shade_recessions(fig, rec: pd.Series | None, row=None, col=None):
    """Shade NBER recessions given monthly 0/1 USREC series."""
    if rec is None or rec.empty:
        return fig
    r = rec.astype(int)
    starts = r.index[(r == 1) & (r.shift(1, fill_value=0) == 0)]
    ends = r.index[(r == 1) & (r.shift(-1, fill_value=0) == 0)]
    for s, e in zip(starts, ends):
        kw = dict(x0=s, x1=e + pd.offsets.MonthEnd(0), fillcolor=C["rec"], line_width=0, layer="below")
        if row:
            fig.add_vrect(row=row, col=col, **kw)
        else:
            fig.add_vrect(**kw)
    return fig


def save(fig, name, width=1200, height=None, scale=2):
    """Write interactive HTML (plotly.js via cdn-free inline in report; here 'directory' to keep small) and PNG."""
    html = CHARTS / f"{name}.html"
    png = CHARTS / f"{name}.png"
    fig.write_html(html, include_plotlyjs="cdn", full_html=True, config={"displaylogo": False})
    fig.write_image(png, width=width, height=height or fig.layout.height or 520, scale=scale)
    return png
