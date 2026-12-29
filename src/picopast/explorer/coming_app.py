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
from picopast.explorer.style import DIVERGING, backdrop, colour_bar, frame
from picopast.explorer.zone_data import days
from picopast.habitat import SEAS

SECOND = {                      # what the second map can show: title, field, range, colour bar, hover text
    "what is normal for these days": ("<b>Normal</b> for these days, 2012–2019", "usual", (0, 100),
                                      "share of the years in which it was hospitable (%)", "hospitable in %{z:.0f}% of the years"),
    "difference from normal": ("<b>Difference from normal</b>", "change", (-60, 60), "points above or below normal",
                               "%{z:+.0f} points from normal")}


@st.cache_resource
def _load(folder: str, zone: str, stamp: float) -> Forecasts:
    return Forecasts(Path(folder), Path(zone))


def maps(F: Forecasts, k: int, second: str) -> go.Figure:
    """The forecast chance, and beside it what is normal for the same days or how far the forecast is from it."""
    r = F.items[k] | {"change": F.items[k]["chance"] - F.items[k]["usual"]}
    title, field, (lo, hi), bar, words = SECOND[second]
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.035, shared_yaxes=True)
    for col, z, zmin, zmax, name, text in ((1, r["chance"], 0, 100, "chance of hospitable water (%)", "forecast: %{z:.0f}%"),
                                           (2, r[field], lo, hi, bar, words)):
        fig.add_trace(backdrop(F.land, np.isfinite(r["chance"]), F.lon, F.lat), row=1, col=col)
        fig.add_trace(go.Heatmap(z=z, x=F.lon, y=F.lat, colorscale=DIVERGING, zmin=zmin, zmax=zmax, colorbar=colour_bar(col, {"title": name}),
                                 hovertemplate="%{y:.1f}°N, %{x:.1f}°E<br>" + text + "<extra></extra>"), row=1, col=col)
    return frame(fig, (f"<b>Forecast</b> for {days(r['start'], r['end'])}", title), clouds=False)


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
        second = st.radio("Second map shows", list(SECOND), key="coming_second")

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
               f"the season alone: {100 * s['season']['right']:.0f}%" if s else "the satellite has not seen these days",
               "Share of cells called right. 'The season' calls a cell hospitable when it usually is at this time of year.")]
    for col, (name, value, under, more) in zip(st.columns(4), tiles):
        col.metric(name, value, help=more)
        col.caption(under)
    st.plotly_chart(maps(F, k, second), use_container_width=True, theme=None, key="coming_maps")

    st.divider()
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("How good is it?")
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
