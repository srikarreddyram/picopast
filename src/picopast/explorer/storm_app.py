"""Storm Explorer (WP8): one storm at a time, with its ocean before and after, the stress index and the held-out model.

The data folder comes from PICOPAST_STORM_DATA (set by ``picopast serve``). Hypothesised ecosystem energy stress, not
a measured effect on animals.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from picopast.explorer.storm_data import PHASES, REGIMES, VAR_LABELS, VARS, StormData

FONT = {"family": "Times New Roman", "color": "black"}
PHASE_LABEL = {"pre": "Before the storm", "post1": "After: first 8-day period", "post2": "After: second 8-day period"}


@st.cache_resource
def _load(path: str) -> StormData:
    return StormData(Path(path))


def _map(frame, title: str, track: pd.DataFrame, zmid=0.0, zmax=None, unit: str = "") -> go.Figure:
    fig = go.Figure(go.Heatmap(z=frame.values, x=frame["lon"].values, y=frame["lat"].values, colorscale="RdBu_r",
                               zmid=zmid, zmin=-zmax if zmax else None, zmax=zmax, colorbar={"title": unit},
                               hovertemplate="lat %{y:.2f}, lon %{x:.2f}: %{z:.3f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=track["lon"], y=track["lat"], mode="lines+markers", name="track",
                             line={"color": "black", "width": 2}, marker={"size": 5, "color": "black"}))
    fig.update_layout(title=title, height=360, margin={"l": 10, "r": 10, "t": 40, "b": 10}, showlegend=False,
                      xaxis_title="longitude (°E)", yaxis_title="latitude (°N)", font=FONT)
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


def _stress_plane(points: pd.DataFrame, thresholds: tuple[float, float]) -> go.Figure:
    fig = go.Figure()
    for r in points.itertuples():
        if not (np.isfinite(r.lnD_pre_q2) and np.isfinite(r.lnD_post_q2)):
            continue
        fig.add_trace(go.Scatter(x=[r.lnS_pre_q2, r.lnS_post_q2], y=[r.lnD_pre_q2, r.lnD_post_q2],
                                 mode="lines+markers", line={"color": "#666666" if r.heatwave != 1 else "black"},
                                 marker={"size": [7, 11], "symbol": ["circle-open", "circle"],
                                         "color": "black"},
                                 hovertemplate=f"{pd.Timestamp(r.time):%d %b %H:%M}: before → after<extra></extra>",
                                 showlegend=False))
    td, ts = thresholds
    if np.isfinite(td):
        fig.add_hline(y=td, line_dash="dash", line_color="black", annotation_text="demand high")
    if np.isfinite(ts):
        fig.add_vline(x=ts, line_dash="dash", line_color="black", annotation_text="supply low")
    fig.update_layout(height=360, margin={"l": 10, "r": 10, "t": 30, "b": 10}, font=FONT,
                      xaxis_title="supply ln S (vs 2012–2019)", yaxis_title="demand ln D (Q10 = 2)",
                      title="Each storm point: open circle before, filled after")
    return fig


def main() -> None:
    data_dir = os.environ.get("PICOPAST_STORM_DATA", "data/products/storm_explorer")
    if not (Path(data_dir) / "points.parquet").exists():
        st.error(f"No Storm Explorer data in {data_dir}. Run `picopast storm-explorer-build`, or "
                 "`picopast serve --demo`.")
        return
    D = _load(data_dir)
    st.title("Storm Explorer")
    st.caption("Cyclones, marine heatwaves and hypothesised ecosystem energy stress in the North Indian Ocean, "
               "2012–2026. Demand = sea temperature through the Q10 rule; supply = chlorophyll-a and POC; both "
               "against 2012–2019. No fauna data: this is not a measured effect on animals.")
    if D.synthetic:
        st.warning("DEMO MODE: synthetic made-up data, not results.")

    storms = D.storm_list()
    labels = {r.sid: f"{r.name} ({pd.Timestamp(r.d0):%d %b %Y}, {r.wind:.0f} kt"
              f"{', heatwave' if r.heatwave == 1 else ''})"
              f"{'' if r.with_dQ else ' - no post-storm data'}" for r in storms.itertuples()}
    complete = storms.index[storms["with_dQ"] > 0]
    with st.sidebar:
        sid = st.selectbox("Storm", list(labels), format_func=labels.get, key="storm_sid",
                           index=int(complete[0]) if len(complete) else 0)
        var = st.radio("Map variable", list(VARS), format_func=VAR_LABELS.get, key="storm_var")
    s = D.summary(sid)
    c = st.columns(5)
    c[0].metric("Peak wind", f"{s['peak_wind']:.0f} kt")
    c[1].metric("Mean speed", f"{s['mean_speed']:.0f} km/h")
    c[2].metric("Heatwave points", f"{s['heatwave_points']} of {s['points']}",
                help="At least 50% of the 150 km disc in a marine heatwave 3 days before the storm.")
    c[3].metric("Mean change in squeeze", "n/a" if not np.isfinite(s["mean_dQ"]) else f"{s['mean_dQ']:+.2f}",
                help="Post-storm minus pre-storm Q (natural log units). Negative = relief.")
    c[4].metric("Median recovery", "n/a" if not np.isfinite(s["recovery_days"]) else f"{s['recovery_days']:.0f} days",
                help="Days until the squeeze returned to its pre-storm value, for relieved points that recovered.")

    track = D.track(sid)
    maps = [D.field(sid, ph, var) for ph in PHASES]
    zmax = float(np.nanpercentile(np.abs(np.concatenate([m.values.ravel() for m in maps])), 98)) or None
    cols = st.columns(3)
    for col, ph, m in zip(cols, PHASES, maps):
        start = D.period(sid, ph)
        title = PHASE_LABEL[ph] + (f", from {start:%d %b %Y}" if start is not None else ", no data")
        col.plotly_chart(_map(m, title, track, zmax=zmax, unit=VAR_LABELS[var].split(" (")[0]),
                         use_container_width=True, key=f"map_{ph}")

    st.divider()
    pts = D.storm_points(sid)
    left, right = st.columns(2)
    with left:
        st.subheader("Stress state before and after")
        region = pts["region"].mode().iloc[0] if pts["region"].notna().any() else "rest of box"
        st.plotly_chart(_stress_plane(pts, D.thresholds_ln(region)), use_container_width=True, key="plane")
        reg = pts[(pts["regime_pre"] >= 0) & (pts["regime_post"] >= 0)]
        if len(reg):
            tab = pd.crosstab(reg["regime_pre"].map(dict(enumerate(REGIMES))),
                              reg["regime_post"].map(dict(enumerate(REGIMES))))
            st.caption(f"Regimes (thresholds learnt from 2012–2019, region: {region}); rows before, columns after.")
            st.dataframe(tab, use_container_width=True)
    with right:
        st.subheader("Model: predicted post-storm squeeze")
        gate = D.meta.get("gate", {})
        passed = gate.get("passes")
        st.caption("LightGBM trained without this storm (leave one storm out). Gate result: "
                   + ("passed" if passed else "failed" if passed is False else "not available"))
        if "pred_lgbm" in pts and pts["pred_lgbm"].notna().any():
            fig = go.Figure()
            t = pts["time"]
            fig.add_trace(go.Scatter(x=t, y=pts["Q_post_q2"], mode="markers+lines", name="observed",
                                     line={"color": "black"}))
            fig.add_trace(go.Scatter(x=t, y=pts["pred_lgbm"], mode="markers+lines", name="model (held out)",
                                     line={"color": "black", "dash": "dash"}))
            fig.add_trace(go.Scatter(x=t, y=pts["Q_pre_q2"], mode="markers", name="persistence (pre-storm)",
                                     marker={"symbol": "x", "color": "#666666"}))
            fig.add_hline(y=0, line_color="#999999", annotation_text="climatology")
            fig.update_layout(height=300, margin={"l": 10, "r": 10, "t": 10, "b": 10}, font=FONT,
                              yaxis_title="post-storm Q", legend={"orientation": "h", "y": -0.25})
            st.plotly_chart(fig, use_container_width=True, key="pred")
            peak = int(pts.sort_values("wind").iloc[-1]["point"])
            sh = D.shap(peak).head(8)
            if len(sh):
                st.caption("SHAP at the peak-wind point (explains the model, not the ocean):")
                st.bar_chart(pd.DataFrame({"contribution": sh}), horizontal=True, height=240, color="#404040")
        else:
            st.caption("No model predictions for this storm (missing pre- or post-storm values).")

    st.divider()
    st.subheader("Community response (picophytoplankton groups)")
    gc = D.group_changes(sid)
    for c in gc.columns[2:]:
        gc[c] = gc[c].map(lambda v: "n/a" if pd.isna(v) else f"{v:+.2f}")
    st.dataframe(gc, use_container_width=True, hide_index=True)
    st.caption("Only picoeukaryotes are a relative index; Synechococcus and Prochlorococcus are EXPLORATORY.")


main()
