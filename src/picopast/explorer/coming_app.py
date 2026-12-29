"""The coming days: a forecast of hospitable water, written down before its days begin.

The forecasts come from PICOPAST_FORECASTS (``results/forecasts``), the land from PICOPAST_ZONE_DATA; ``picopast serve``
sets both.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from picopast.explorer.coming_data import Forecasts
from picopast.explorer.style import DIVERGING, FONT, backdrop, colour_bar, frame
from picopast.explorer.zone_data import days
from picopast.habitat import SEAS
from picopast.habitat_report import GIVE, GREY, GRID, TAKE

SECOND = {                      # what the second map can show: title, field, range, colour bar, hover text, colours
    "what is normal for these days": ("<b>Normal</b> for these days, 2012–2019", "usual", (0, 100), {"title": "share of the years in which it was hospitable (%)"},
                                      "hospitable in %{z:.0f}% of the years", DIVERGING),
    "difference from normal": ("<b>Difference from normal</b>", "change", (-60, 60), {"title": "points above or below normal"}, "%{z:+.0f} points from normal", DIVERGING)}
NETWORK = {"what a deep network says": ("<b>A deep network</b> for the same days", "network", (0, 100), {"title": "chance of hospitable water (%)"},
                                        "deep network: %{z:.0f}%", DIVERGING)}
VIOLET = "#6b3fa0"               # the deep network's line; orange and blue stay with heatwaves and cyclones
AFTER = {                       # only for days that the satellite has seen since
    "what the satellite then saw": ("<b>What the satellite then saw</b>", "seen", (0, 1), {"tickvals": [0.25, 0.75], "ticktext": ["not hospitable", "hospitable"]},
                                    "%{customdata}", [[0, TAKE], [0.5, TAKE], [0.5, GIVE], [1, GIVE]]),
    "where the forecast was wrong": ("<b>Where the forecast was wrong</b>", "wrong", (0, 1), {"tickvals": [0.25, 0.75], "ticktext": ["right", "wrong"]},
                                     "%{customdata}", [[0, "#dfe8e4"], [0.5, "#dfe8e4"], [0.5, "black"], [1, "black"]])}
WORDS = {"seen": ("not hospitable", "hospitable"), "wrong": ("the forecast was right", "the forecast was wrong")}


@st.cache_resource
def _load(folder: str, zone: str, stamp: float) -> Forecasts:
    return Forecasts(Path(folder), Path(zone))


def maps(F: Forecasts, k: int, second: str) -> go.Figure:
    """The forecast chance, and beside it what the satellite then saw, what is normal for the same days, a difference, or the deep network's forecast."""
    r = dict(F.items[k])
    r["change"] = r["chance"] - r["usual"]
    if r["seen"] is not None:
        r["wrong"] = np.where(np.isfinite(r["seen"]) & np.isfinite(r["chance"]), (r["chance"] >= 50) != (r["seen"] == 1), np.nan)
    title, field, (lo, hi), bar, words, colours = (SECOND | NETWORK | AFTER)[second]
    if field == "network":
        title += f", written down {pd.Timestamp(r['network_made']):%-d %b %Y}"
    names = np.where(r[field] == 1, *WORDS[field][::-1]) if field in WORDS else None
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.035, shared_yaxes=True)
    for col, z, zmin, zmax, more, text, scale in ((1, r["chance"], 0, 100, {"title": "chance of hospitable water (%)"}, "forecast: %{z:.0f}%", DIVERGING),
                                                  (2, r[field], lo, hi, bar, words, colours)):
        fig.add_trace(backdrop(F.land, np.isfinite(r["chance"]), F.lon, F.lat), row=1, col=col)
        fig.add_trace(go.Heatmap(z=z, x=F.lon, y=F.lat, colorscale=scale, zmin=zmin, zmax=zmax, colorbar=colour_bar(col, more), customdata=names if col == 2 else None,
                                 hovertemplate="%{y:.1f}°N, %{x:.1f}°E<br>" + text + "<extra></extra>"), row=1, col=col)
    return frame(fig, (f"<b>Forecast</b> for {days(r['start'], r['end'])}", title), clouds=second in AFTER)


def score_line(F: Forecasts) -> go.Figure | None:
    """Share right, period by period, for days 9 to 16: the forecast against the season and, where there is one, the deep network. The live part starts empty."""
    T = F.running()
    if T.empty:
        return None
    T["day"] = pd.to_datetime(T["start"]) + (pd.to_datetime(T["end"]) - pd.to_datetime(T["start"])) / 2
    T["days"] = [days(a, b) for a, b in zip(T["start"], T["end"])]
    fig = go.Figure()
    lines = [("season", "the season alone", GREY, {"color": "white", "line": {"color": GREY, "width": 2}}), ("network", "a deep network", VIOLET, {"color": VIOLET, "symbol": "diamond"}),
             ("forecast", "the forecast", "black", {"color": "black"})]
    for who, name, line, mark in lines if F.beside else (lines[0], lines[2]):
        for live, part in T.groupby("live"):
            fig.add_trace(go.Scatter(x=part["day"], y=part[who], name=name, legendgroup=who, showlegend=bool(live == T["live"].iloc[0]), mode="lines+markers",
                                     line={"color": line, "width": 2}, marker={"size": 9, **mark}, customdata=part["days"],
                                     hovertemplate=f"{name}: %{{y:.0f}}% right<br>%{{customdata}}<extra></extra>"))
    shown = T[["forecast", "season", "network"]]
    low = np.nanmin(shown.to_numpy()) if shown.notna().any(axis=None) else 70
    bottom = 5 * np.floor(low / 5) - 5
    live = T[T["live"]]
    if len(live):
        a, b = pd.Timestamp(live["start"].iloc[0]), pd.Timestamp(live["end"].iloc[-1])
        fig.add_vrect(x0=a, x1=b, fillcolor="#eef4fc", line_width=0, layer="below")
        fig.add_annotation(x=a, y=1.0, xref="x", yref="paper", xanchor="left", yanchor="bottom", showarrow=False, font=FONT,
                           text=f"<b>Live</b>: {len(live)} periods, {live['forecast'].notna().sum()} seen so far")
    if (~T["live"]).any():
        fig.add_annotation(x=T["day"].iloc[0], y=1.0, xref="x", yref="paper", xanchor="left", yanchor="bottom", showarrow=False, font=FONT, text="<b>Practice</b>")
    fig.update_xaxes(showgrid=False, tickformat="%-d %b<br>%Y")
    fig.update_yaxes(range=[bottom, 100], ticksuffix="%", gridcolor=GRID, zeroline=False)
    return fig.update_layout(height=320, margin={"l": 50, "r": 15, "t": 55, "b": 40}, font=FONT, plot_bgcolor="white", paper_bgcolor="white", hovermode="closest",
                             hoverlabel={"font": FONT, "bgcolor": "white"}, legend={"orientation": "h", "x": 0, "xanchor": "left", "y": 1.13, "yanchor": "bottom"})


def main() -> None:
    folder = os.environ.get("PICOPAST_FORECASTS", "results/forecasts")
    zone = os.environ.get("PICOPAST_ZONE_DATA", "data/products/zone_explorer")
    scores = Path(folder) / "scores.json"
    if not scores.exists() or not (Path(zone) / "zones.nc").exists():
        st.error(f"No forecast in {folder}. Run `picopast forecast-now --fetch`, or `picopast serve --demo`.")
        return
    F = _load(folder, zone, scores.stat().st_mtime)              # a new forecast shows after a reload of the page
    with st.sidebar:
        pick = st.radio if len(F.items) <= 6 else st.selectbox                     # a new forecast comes every 8 days until May 2027
        k = pick("Forecast for", range(len(F.items)), format_func=F.label, key="coming_k")
        after = AFTER if F.items[k]["seen"] is not None else {}
        network = NETWORK if F.items[k]["network"] is not None else {}
        second = st.radio("Second map shows", [*after, *SECOND, *network], key="coming_second_seen" if after else "coming_second")

    st.title("The coming days")
    if F.synthetic:
        st.warning("DEMO MODE: synthetic made-up data, not results.")
    st.markdown("#### Where will the water be hospitable next?")
    st.markdown("**Each forecast is written down with its date and never changed.** When the satellite has seen the days, the score "
                "appears here, whatever it is.")

    r = F.items[k]
    s = r["score"]
    tiles = [(sea, f"{100 * r['expected'][sea]:.0f}%", f"expected to be hospitable; normal for these days: {100 * r['normal'][sea]:.0f}%",
              "Share of the study waters. Hospitable: the picoeukaryote relative index is above that sea's 2012–2019 median.") for sea in SEAS]
    tiles += [("Written down", F.made(k), f"from satellite data up to {pd.Timestamp(r['data_until']):%-d %b %Y}"
               + ("" if r["before_it_began"] else "; the first days had begun"), "The date is stored in the file, and the file is in the "
               "project's public repository."),
              ("Called right", f"{100 * s['p']['right']:.0f}%" if s else "not yet",
               f"the season alone: {100 * s['season']['right']:.0f}%" + (f"; a deep network: {100 * n['network']['right']:.0f}%" if (n := r["network_score"]) else "")
               if s else "the satellite has not seen these days",
               "Share of cells called right. 'The season' calls a cell hospitable when it usually is at this time of year.")]
    for col, (name, value, under, more) in zip(st.columns(4), tiles):
        col.metric(name, value, help=more)
        col.caption(under)
    st.plotly_chart(maps(F, k, second), use_container_width=True, theme=None, key="coming_maps")

    st.divider()
    if (fig := score_line(F)) is not None:
        st.subheader("How often is it right?")
        st.markdown("Share of the water called right for days 9 to 16, in every 8-day period. The practice periods were forecast afterwards, by the same model, "
                    "which had learned from 2012–2019 only. **The live periods are forecast before they begin**, and only these count."
                    + (" A deep network forecasts the same days beside it; the two are compared once, when the last period has been seen." if F.beside else ""))
        st.plotly_chart(fig, use_container_width=True, theme=None, key="coming_score")
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("In numbers")
        st.markdown("\n".join(f"- {t}" for t in F.record()))
    with right:
        st.subheader("What it runs on")
        st.markdown("The last four 8-day maps from **NOAA-20**, the season and the place. Suomi NPP, the satellite behind our record, was "
                    "switched off on 2 November 2026.")
    with st.expander("Every forecast so far", expanded=True):
        st.dataframe(F.table(), hide_index=True, use_container_width=True)
    st.caption("It forecasts a satellite index of one phytoplankton group, the picoeukaryotes. It is not a cell count, it says nothing about "
               "fish, and it is not a warning service. It does not know which cyclones will come.")


main()
