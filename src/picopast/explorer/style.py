"""What the maps of the app share: font, colours, and the frame around two linked maps."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from picopast.habitat_report import GIVE, GREY, LAND, TAKE

FONT = {"family": "Times New Roman", "color": "black", "size": 15}
DIVERGING = [[0, "#8c3a12"], [0.25, TAKE], [0.5, "#efefef"], [0.75, GIVE], [1, "#173f73"]]
OUTSIDE = "#efeee9"              # sea that no cyclone comes near: not in the study


def backdrop(land: np.ndarray, cells: np.ndarray, lon: np.ndarray, lat: np.ndarray) -> go.Heatmap:
    """Land and the sea outside the study; the study waters stay empty."""
    return go.Heatmap(z=np.where(land, 1.0, np.where(cells, np.nan, 0.0)), x=lon, y=lat, zmin=0, zmax=1, showscale=False, hoverinfo="skip",
                      colorscale=[[0, OUTSIDE], [0.5, OUTSIDE], [0.5, LAND], [1, LAND]])


def colour_bar(col: int, more: dict) -> dict:
    """A horizontal colour bar under map `col` (1 or 2); `more` may hold a title and tick texts."""
    side = {"side": "bottom"} | ({"text": more["title"]} if "title" in more else {})
    return dict(more, title=side, orientation="h", x=0.241 if col == 1 else 0.759, len=0.36, y=-0.09, yanchor="top", thickness=11,
                outlinewidth=0)


def frame(fig: go.Figure, titles: tuple[str, str], clouds: bool = True) -> go.Figure:
    """Two maps side by side on linked axes, with their titles and a legend for what is not data."""
    for name, colour in ((("no view (cloud)", "white"),) if clouds else ()) + (("outside the study waters", OUTSIDE),):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name, marker={
            "symbol": "square", "size": 13, "color": colour, "line": {"color": GREY, "width": 1}}), row=1, col=1)
    for col, t in enumerate(titles, 1):
        fig.add_annotation(text=t, x=0, y=1.02, xref=f"x{'' if col == 1 else 2} domain", yref="paper", showarrow=False,
                           xanchor="left", yanchor="bottom", font=dict(FONT, size=17))
    fig.update_xaxes(range=[50, 100], constrain="domain", showgrid=False, zeroline=False, tickvals=[60, 70, 80, 90],
                     ticktext=["60°E", "70°E", "80°E", "90°E"])
    fig.update_yaxes(range=[5, 25], ticksuffix="°N", constrain="domain", constraintoward="top", showgrid=False,
                     zeroline=False, dtick=10, tick0=5)
    fig.update_layout(xaxis2={"matches": "x"}, yaxis2={"matches": "y"}, yaxis={"scaleanchor": "x", "scaleratio": 1},
                      height=430, margin={"l": 45, "r": 15, "t": 34, "b": 150}, font=FONT, plot_bgcolor="white",
                      paper_bgcolor="white", hoverlabel={"font": FONT, "bgcolor": "white"}, showlegend=True,
                      legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.40, "yanchor": "top"})
    return fig
