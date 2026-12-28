"""Entry point of ``picopast serve``: one app, four views: the whole sea, the coming days, one storm, and the record itself."""

import runpy
from pathlib import Path

import streamlit as st

from picopast.meta import PROJECT_TITLE, TITLE_STATUS

st.set_page_config(page_title="PicoPast", layout="wide")
st.markdown("<style>[data-testid='stMainBlockContainer'] {padding: 2.2rem 2.5rem 2rem}</style>", unsafe_allow_html=True)
VIEWS = {"Hospitable water": ("zone_app.py", "The whole sea, 8 days at a time"),
         "The coming days": ("coming_app.py", "A forecast written down before its days"),
         "Storm Explorer": ("storm_app.py", "One cyclone, before and after"),
         "Picophytoplankton records": ("app.py", "The satellite record behind it all")}
with st.sidebar:
    view = st.radio("View", list(VIEWS), captions=[c for _, c in VIEWS.values()], key="view")
    st.caption(f"{PROJECT_TITLE} ({TITLE_STATUS})")
runpy.run_path(str(Path(__file__).with_name(VIEWS[view][0])), run_name="__page__")
