"""PicoPast Explorer (Streamlit). Run with ``picopast serve`` (real data) or ``picopast serve --demo`` (synthetic).

The data folder comes from the PICOPAST_EXPLORER_DATA environment variable (set by ``picopast serve``).
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from picopast.explorer.data import GROUPS, NAMES, UNITS, ExplorerData


@st.cache_resource
def _load(path: str) -> ExplorerData:
    return ExplorerData(Path(path))


def _map(frame, title: str, colorscale: str = "Viridis", zmid=None, track: pd.DataFrame | None = None,
         overlay=None, unit: str = "", height: int = 430) -> go.Figure:
    fig = go.Figure(go.Heatmap(z=frame.values, x=frame.lon, y=frame.lat, colorscale=colorscale, zmid=zmid,
                               colorbar={"title": unit}, hovertemplate="lat %{y:.2f}, lon %{x:.2f}: %{z:.3f}"
                               "<extra></extra>"))
    if overlay is not None:
        yy, xx = np.nonzero(overlay)
        fig.add_trace(go.Scatter(x=frame.lon[xx], y=frame.lat[yy], mode="markers", name="out of range > 20%",
                                 marker={"symbol": "x", "size": 5, "color": "black"}))
    if track is not None and len(track):
        fig.add_trace(go.Scatter(x=track["lon"], y=track["lat"], mode="lines+markers", name="storm track",
                                 line={"color": "white", "width": 2}, marker={"size": 5, "color": "white"}))
    fig.update_layout(title=title, height=height, margin={"l": 10, "r": 10, "t": 40, "b": 10},
                      xaxis_title="longitude (°E)", yaxis_title="latitude (°N)",
                      legend={"orientation": "h", "y": -0.15}, font={"family": "Times New Roman", "color": "black"})
    fig.update_xaxes(constrain="domain")
    fig.update_yaxes(scaleanchor="x", scaleratio=1, constrain="domain")   # shrink the plot, not stretch the axis
    return fig


def main() -> None:
    data_dir = os.environ.get("PICOPAST_EXPLORER_DATA", "data/products/explorer")
    if not (Path(data_dir) / "explorer.nc").exists():
        st.error(f"No Explorer data in {data_dir}. Run `picopast explorer-build`, or `picopast serve --demo`.")
        return
    D = _load(data_dir)
    st.title("PicoPast Explorer")
    st.caption("Back-extended picophytoplankton estimates for the North Indian Ocean, 2012–2026 (VIIRS SNPP, "
               "Route A). Values are model estimates of NASA's MOANA output, not cell counts.")
    if D.synthetic:
        st.warning("DEMO MODE: synthetic made-up data, not PicoPast results.")

    with st.sidebar:
        group = st.selectbox("Group", GROUPS, format_func=lambda g: NAMES[g], key="group")
        months = D.months
        month = st.select_slider("Month", options=list(months), value=months[-1],
                                 format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"), key="month")
        layer = st.radio("Layer", ["median", "5%", "95%", "interval width"], key="layer")
        show_oor = st.checkbox("Mark cells with out-of-range inputs", value=False, key="oor")

    tier = D.tiers.get(group, "")
    badge = "🟢" if tier == "relative index" else "🟠"
    st.subheader(f"{NAMES[group]}  {badge} {tier}")
    if tier != "relative index":
        st.info("EXPLORATORY: this group did not pass the trust gate. Show it as an attempt, not a result.")

    col_map, col_side = st.columns([3, 1])
    f = D.field(group, month, layer)
    overlay = None
    if show_oor:
        o = D.out_of_range(group, month).values
        overlay = np.nan_to_num(o) > 0.2
    with col_map:
        unit = "difference" if layer == "interval width" else UNITS[group]
        st.plotly_chart(_map(f, f"{NAMES[group]}, {layer}, {pd.Timestamp(month):%B %Y}", overlay=overlay, unit=unit),
                        use_container_width=True, key="main_map")
    with col_side:
        share = D.out_of_range_share(group, month)
        st.metric("Out-of-range share (this month)", "n/a" if not np.isfinite(share) else f"{100 * share:.1f}%",
                  help="Share of pixels with at least one input outside the range seen in training.")
        top = D.shap_top(group)
        st.markdown("**What the model uses (SHAP)**")
        if len(top):
            st.bar_chart(pd.DataFrame({"share of mean |SHAP|": 100 * top}), horizontal=True, height=260)
            st.caption("SHAP explains the model, not the ocean; correlated inputs share credit.")
        else:
            st.caption("No SHAP results in this data set.")

    st.divider()
    st.subheader("Storms: before and after")
    storms = D.storm_list()
    if storms.empty:
        st.caption("No storm tracks in this data set.")
        return
    labels = {r.sid: f"{r.name} ({pd.Timestamp(r.d0):%d %b %Y}, {r.wind:.0f} kt)" for r in storms.itertuples()}
    sid = st.selectbox("Storm", list(labels), format_func=labels.get, key="storm")
    ba = D.before_after(group, sid)
    if not ba:
        st.caption("No 8-day period before and after this storm in the data.")
        return
    tr = D.track(sid)
    c1, c2, c3 = st.columns(3)
    c1.plotly_chart(_map(ba["before"], f"Before: 8 days from {ba['before_period']:%d %b %Y}", track=tr,
                         unit=UNITS[group], height=280), use_container_width=True, key="before")
    c2.plotly_chart(_map(ba["after"], f"After: 8 days from {ba['after_period']:%d %b %Y}", track=tr,
                         unit=UNITS[group], height=280), use_container_width=True, key="after")
    c3.plotly_chart(_map(ba["diff"], "After − before", colorscale="RdBu_r", zmid=0, track=tr, unit="change", height=280),
                    use_container_width=True, key="diff")
    change = ba["mean_change_near_track"]
    st.metric("Mean change within 3° of the track", "n/a" if not np.isfinite(change) else f"{change:+.3f}",
              help=f"{ba['n_cells']} cells with values in both periods.")


main()
