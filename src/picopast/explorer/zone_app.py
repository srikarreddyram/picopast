"""Hospitable water: the story on a map, 8 days at a time.

For any 8-day period from 2020 on: the forecast, what the satellite then saw, the heatwaves and the cyclones, next to the
balance over 2012-2026. The data folder comes from PICOPAST_ZONE_DATA (set by ``picopast serve``).
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from picopast.explorer.zone_data import MIN_CELLS, RECENT_DAYS, WATERS, ZoneData
from picopast.habitat_report import GIVE, GREY, LAND, TAKE, minus

FONT = {"family": "Times New Roman", "color": "black", "size": 15}
DIVERGING = [[0, "#8c3a12"], [0.25, TAKE], [0.5, "#efefef"], [0.75, GIVE], [1, "#173f73"]]
BLUES = [[0, "#eef5fd"], [0.33, "#84b9f3"], [0.67, "#257de0"], [1, "#0e3d7e"]]
OUTSIDE = "#efeee9"              # sea that no cyclone comes near: not in the study
TWO = [[0, TAKE], [0.5, TAKE], [0.5, GIVE], [1, GIVE]]
SEEN = {                        # what the second map can show: field, colours, range, colour bar, hover text
    "hospitable or not": ("observed", TWO, (0, 100), {"tickvals": [25, 75], "ticktext": ["not hospitable", "hospitable"]},
                          "%{customdata[3]}"),
    "difference from normal": ("change", DIVERGING, (-100, 100), {"title": "points above or below normal"},
                               "%{z:+.0f} points from normal"),
    "relative index": ("index", BLUES, (-1, 2.5), {"title": "relative index (standard deviations)"}, "index %{z:.2f}")}
MADE = {1: "the day before (days 1 to 8)", 2: "9 days before (days 9 to 16)"}
WATER_COLOUR = dict(zip(WATERS, (GIVE, TAKE, GREY)))


@st.cache_resource
def _load(path: str) -> ZoneData:
    return ZoneData(Path(path))


# ---------------------------------------------------------------- moving through time

def _go(D: ZoneData, k: int, keep_storm: bool = False) -> None:
    k = int(np.clip(k, 0, len(D.starts) - 1))
    st.session_state["zone_k"] = k
    st.session_state["zone_date"] = D.starts[k].date()
    if not keep_storm:
        st.session_state["zone_storm"] = None


def _to_date(D: ZoneData) -> None:
    _go(D, D.starts.searchsorted(pd.Timestamp(st.session_state["zone_date"]), side="right") - 1)


def _to_storm(D: ZoneData, period: dict) -> None:
    sid = st.session_state["zone_storm"]
    if sid is not None:
        _go(D, period[sid], keep_storm=True)


# ---------------------------------------------------------------- figures

def _hover(m: dict, cells: np.ndarray) -> np.ndarray:
    """Per cell: normal share, days in a heatwave, cyclone yes or no, and the satellite's verdict in words."""
    seen = np.where(np.isfinite(m["observed"]), np.where(m["observed"] >= 50, "hospitable", "not hospitable"), "cloud")
    return np.dstack([np.nan_to_num(m["normal"]).astype(int).astype(object), np.nan_to_num(m["heatwave"]).astype(int),
                      np.where(m["cyclone"], "yes", "no"), np.where(cells, seen, "")])


def maps(D: ZoneData, k: int, lead: int, layer: str, heat: bool, cyclones: bool) -> go.Figure:
    """Forecast and observation on linked axes: zooming one map zooms the other."""
    m = D.maps(k, lead)
    field, colours, (lo, hi), bar, text = SEEN[layer]
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.035, shared_yaxes=True)
    where = "%{y:.1f}°N, %{x:.1f}°E<br>"
    more = "<br>normal for the season: %{customdata[0]}%<br>days in a heatwave: %{customdata[1]}%" \
           "<br>cyclone in the last two months: %{customdata[2]}<extra></extra>"
    info = _hover(m, D.cells)
    for col, z, scale, zmin, zmax, cbar, words in (
            (1, m["forecast"], DIVERGING, 0, 100, {"title": "chance of hospitable water (%)"}, "forecast: %{z:.0f}%"),
            (2, m[field], colours, lo, hi, bar, text)):
        fig.add_trace(go.Heatmap(z=np.where(D.land, 1.0, np.where(D.cells, np.nan, 0.0)), x=D.lon, y=D.lat, zmin=0, zmax=1,
                                 colorscale=[[0, OUTSIDE], [0.5, OUTSIDE], [0.5, LAND], [1, LAND]], showscale=False,
                                 hoverinfo="skip"), row=1, col=col)
        side = {"side": "bottom"} | ({"text": cbar["title"]} if "title" in cbar else {})
        fig.add_trace(go.Heatmap(z=z, x=D.lon, y=D.lat, colorscale=scale, zmin=zmin, zmax=zmax, customdata=info,
                                 hovertemplate=where + words + more,
                                 colorbar=dict(cbar, title=side, orientation="h", x=0.241 if col == 1 else 0.759, len=0.36,
                                               y=-0.09, yanchor="top", thickness=11, outlinewidth=0)), row=1, col=col)
        if heat:
            yy, xx = np.nonzero(D.hot(k))
            keep = (yy % D.dots == 0) & (xx % D.dots == 0)
            fig.add_trace(go.Scatter(x=D.lon[xx[keep]], y=D.lat[yy[keep]], mode="markers", name="in a heatwave",
                                     marker={"size": 2.6, "color": "black"}, legendgroup="heat", showlegend=col == 1,
                                     hoverinfo="skip"), row=1, col=col)
        if cyclones:
            fig.add_trace(go.Contour(z=m["cyclone"].astype(float), x=D.lon, y=D.lat, showscale=False, hoverinfo="skip",
                                     contours={"start": 0.5, "end": 0.5, "size": 1, "coloring": "none"},
                                     line={"color": "black", "width": 1.3, "smoothing": 0}, legendgroup="reach",
                                     showlegend=False),
                          row=1, col=col)
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", line={"color": "black", "width": 1.3},
                                     name="water a cyclone reached in the last 64 days", legendgroup="reach",
                                     showlegend=col == 1 and bool(m["cyclone"].any())), row=1, col=col)
            for i, (_, g) in enumerate(D.recent_tracks(k).groupby("sid")):
                fig.add_trace(go.Scatter(x=g["lon"], y=g["lat"], mode="lines", line={"color": "white", "width": 6},
                                         hoverinfo="skip", showlegend=False), row=1, col=col)
                fig.add_trace(go.Scatter(x=g["lon"], y=g["lat"], mode="lines", line={"color": "black", "width": 3},
                                         name="cyclone track", legendgroup="track", showlegend=col == 1 and i == 0,
                                         customdata=np.column_stack([g["name"].str.title(), g["time"].dt.strftime(
                                             "%d %b %Y"), g["wind"]]),
                                         hovertemplate="%{customdata[0]}, %{customdata[1]}, %{customdata[2]:.0f} kt"
                                                       "<extra></extra>"), row=1, col=col)
                top = g.loc[g["wind"].idxmax()]
                fig.add_annotation(x=top["lon"], y=top["lat"], text=f"{top['name'].title()}", showarrow=False, yshift=13,
                                   bgcolor="rgba(255,255,255,0.8)", borderpad=1, font=dict(FONT, size=14), row=1, col=col)
    for name, colour in (("no view (cloud)", "white"), ("outside the study waters", OUTSIDE)):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name, marker={
            "symbol": "square", "size": 13, "color": colour, "line": {"color": GREY, "width": 1}}), row=1, col=1)
    for col, t in ((1, f"<b>Forecast</b> for {D.span(k)}"), (2, "<b>What the satellite then saw</b>")):
        fig.add_annotation(text=t, x=0, y=1.02, xref=f"x{'' if col == 1 else 2} domain", yref="paper", showarrow=False,
                           xanchor="left", yanchor="bottom", font=dict(FONT, size=17))
    fig.update_xaxes(range=[50, 100], constrain="domain", showgrid=False, zeroline=False, tickvals=[60, 70, 80, 90],
                     ticktext=["60°E", "70°E", "80°E", "90°E"])
    fig.update_yaxes(range=[5, 25], ticksuffix="°N", constrain="domain", constraintoward="top", showgrid=False,
                     zeroline=False, dtick=10, tick0=5)
    fig.update_layout(xaxis2={"matches": "x"}, yaxis2={"matches": "y"}, yaxis={"scaleanchor": "x", "scaleratio": 1},
                      height=430, margin={"l": 45, "r": 15, "t": 34, "b": 150}, font=FONT, plot_bgcolor="white",
                      paper_bgcolor="white", hoverlabel={"font": FONT, "bgcolor": "white"},
                      legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.40, "yanchor": "top"})
    return fig


def _bar(fig: go.Figure, y: str, value: float, colour: str, label: str, interval=None, hover: str = "", width: float = 0.4,
         **cell) -> None:
    err = None if interval is None else {"type": "data", "symmetric": False, "array": [interval[1] - value],
                                         "arrayminus": [value - interval[0]], "color": "black", "thickness": 1.3, "width": 0}
    fig.add_trace(go.Bar(x=[value], y=[y], orientation="h", width=width, marker={"color": colour}, error_x=err,
                         showlegend=False, hovertemplate=hover + "<extra></extra>"), **cell)
    fig.add_annotation(x=value, y=y, text=f"<b>{label}</b>", showarrow=False, yshift=26 if value else 0, bgcolor="white",
                       borderpad=1, font=dict(FONT, size=16), **cell)


def _style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_xaxes(showgrid=True, gridcolor="#e6e5e0", zeroline=True, zerolinecolor="#6b6a63", zerolinewidth=1)
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    fig.update_layout(height=height, margin={"l": 10, "r": 10, "t": 48, "b": 45}, font=FONT, plot_bgcolor="white",
                      paper_bgcolor="white", hoverlabel={"font": FONT, "bgcolor": "white"})
    return fig


def by_water(W: pd.DataFrame) -> go.Figure:
    """These 8 days: hospitable water against normal, and for cyclone water also where it stood before the cyclone."""
    fig, big = go.Figure(), 10.0
    for r in W.to_dict("records"):
        enough, name = r["cells seen"] >= MIN_CELLS, r["water"].capitalize()
        _bar(fig, name, r["now"] if enough else 0.0, WATER_COLOUR[r["water"]],
             minus(f"{r['now']:+.0f}") if enough else "too little seen",
             hover=f"{r['water']}: {r['share of the sea']:.0f}% of the sea, {r['cells seen']:,} cells seen")
        if enough:
            big = max(big, abs(r["now"]), abs(np.nan_to_num(r["before the cyclone"])))
        if enough and np.isfinite(r["before the cyclone"]):
            fig.add_trace(go.Scatter(x=[r["before the cyclone"]], y=[name], mode="markers", name="before the cyclone",
                                     marker={"symbol": "circle", "size": 13, "color": "white",
                                             "line": {"color": "black", "width": 2}},
                                     hovertemplate="before the cyclone: %{x:+.0f}<extra></extra>"))
    fig.update_xaxes(title="hospitable water against normal (points)", range=[-1.25 * big, 1.25 * big])
    fig.update_layout(legend={"orientation": "h", "x": 0, "y": 1.0, "yanchor": "bottom"}, showlegend=True)
    return _style(fig, 300)


def balance(b: dict) -> go.Figure:
    """2012-2026: strength where it happens, reach, and the balance the two make."""
    panels = (("strength", "<b>Strength</b> where it happens", "points", "{:+.0f}"),
              ("reach", "<b>Reach</b> on an average day", "% of the sea", "{:.0f}%"),
              ("water", "<b>Balance</b> on an average day", "thousand km²", "{:+,.0f}"))
    fig = make_subplots(rows=1, cols=3, horizontal_spacing=0.05, shared_yaxes=True)
    for col, (key, title, unit, fmt) in enumerate(panels, 1):
        for name, colour, (v, lo, hi) in zip(("Heatwaves", "Cyclones"), (TAKE, GIVE), b[key]):
            _bar(fig, name, v, colour, minus(fmt.format(v)), (lo, hi),
                 minus(f"{name}: {v:,.1f} [{lo:,.1f}, {hi:,.1f}]"), width=0.3, row=1, col=col)
        fig.add_annotation(text=title, x=0, y=1.04, xref=f"x{'' if col == 1 else col} domain", yref="paper",
                           showarrow=False, xanchor="left", yanchor="bottom", font=dict(FONT, size=15))
        fig.update_xaxes(title=unit, row=1, col=col)
    return _style(fig, 300)


# ---------------------------------------------------------------- the page

def _share(x: float, digits: int = 0) -> str:
    return "n/a" if not np.isfinite(x) else f"{x:.{digits}f}%"


def _sidebar(D: ZoneData):
    storms, last = D.storm_list(), len(D.starts) - 1
    names = {r.sid: f"{r.name.title()} ({r.last:%b %Y}, {r.wind:.0f} kt)" + ("" if r.seen >= MIN_CELLS else ", under cloud")
             for r in storms.itertuples()}
    k = st.session_state["zone_k"]
    with st.sidebar:
        st.selectbox("Jump to the days after a cyclone", list(names), index=None, format_func=names.get, key="zone_storm",
                     placeholder="choose a cyclone", on_change=_to_storm, args=(D, dict(zip(storms["sid"], storms["period"]))))
        st.date_input("Or go to a date", min_value=D.starts[0].date(), max_value=D.ends[-1].date(), key="zone_date",
                      on_change=_to_date, args=(D,), format="DD/MM/YYYY")
        a, b = st.columns(2)
        a.button("8 days back", on_click=_go, args=(D, k - 1), disabled=k == 0, use_container_width=True, key="zone_back")
        b.button("8 days on", on_click=_go, args=(D, k + 1), disabled=k == last, use_container_width=True, key="zone_on")
        lead = st.radio("Forecast made", list(MADE), format_func=MADE.get, key="zone_lead")
        layer = st.radio("Satellite map shows", list(SEEN), key="zone_layer")
        heat = st.checkbox("Mark heatwaves", True, key="zone_heat")
        cyclones = st.checkbox("Mark cyclones", True, key="zone_cyclones")
    return lead, layer, heat, cyclones


def main() -> None:
    folder = os.environ.get("PICOPAST_ZONE_DATA", "data/products/zone_explorer")
    if not (Path(folder) / "meta.json").exists():
        st.error(f"No hospitable-water data in {folder}. Run `picopast zone-explorer-build`, or `picopast serve --demo`.")
        return
    D = _load(folder)
    if "zone_k" not in st.session_state:
        _go(D, D.opening())
    k = st.session_state["zone_k"]
    if "zone_date" not in st.session_state:                 # back from another view: the date widget starts afresh
        st.session_state["zone_date"] = D.starts[k].date()
    lead, layer, heat, cyclones = _sidebar(D)

    st.title("Hospitable water")
    if D.synthetic:
        st.warning("DEMO MODE: synthetic made-up data, not results.")
    st.markdown(f"#### {D.meta['question']}")
    st.markdown(f"**{D.meta['answer']}**")

    n = D.numbers(k, lead)
    tiles = (("Hospitable water", n["hospitable"], f"normal for the season: {_share(n['normal'])}",
              "Share of the sea the satellite saw. Hospitable: the picoeukaryote relative index is above that sea's "
              "2012–2019 median. Normal: how often each place was hospitable at this time of year in 2012–2019."),
             ("In a heatwave", n["in_heatwave"], "of the sea, at least half the days", "Marine heatwave: warmer than 9 in 10 "
              "of the days at this time of year in 1991–2020, for 5 days or more."),
             ("After a cyclone", n["after_cyclone"], f"of the sea, last {RECENT_DAYS} days", "Within 150 km of the track of a "
              "cyclone of 34 knots or more."),
             ("Forecast right", n["right"], f"the season alone: {_share(n['season_right'])}", "Share of cells called right. "
              "'The season' calls a cell hospitable when it usually is at this time of year."),
             ("Seen by the satellite", n["seen"], "of the sea; the rest was cloud", "VIIRS on Suomi NPP, 8-day maps."))
    for col, (name, value, under, more) in zip(st.columns(5), tiles):
        col.metric(name, _share(value), help=more)
        col.caption(under)
    st.plotly_chart(maps(D, k, lead, layer, heat, cyclones), use_container_width=True, theme=None, key="zone_maps")
    st.caption(D.meta["forecast"])

    st.divider()
    W = D.by_water(k)
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.subheader("These 8 days")
        st.markdown(D.reading(k))
        st.plotly_chart(by_water(W), use_container_width=True, theme=None, key="zone_water")
    with right:
        st.subheader("All of 2012 to 2026")
        st.markdown(D.meta["meaning"])
        st.plotly_chart(balance(D.meta["balance"]), use_container_width=True, theme=None, key="zone_balance")
    with st.expander("The numbers behind the two charts"):
        a, b = st.columns([2, 3], gap="large")
        a.dataframe(W.round(1), hide_index=True, use_container_width=True)
        b.dataframe(D.balance_table(), hide_index=True, use_container_width=True)
    st.caption("One 8-day period is an example; the balance uses all of them, compares like with like, and gives 95% "
               "intervals. Associations, not causes. The index is a relative index from satellite colour, not a cell count.")


main()
