"""Entry point of ``picopast serve``: the Storm Explorer and the PicoPast records, as two views of one app."""

import runpy
from pathlib import Path

import streamlit as st

from picopast.meta import PROJECT_TITLE, TITLE_STATUS

st.set_page_config(page_title="PicoPast Storm Explorer", layout="wide")
VIEWS = {"Storm Explorer": "storm_app.py", "Picophytoplankton records": "app.py"}
with st.sidebar:
    view = st.radio("View", list(VIEWS), key="view")
    st.caption(f"{PROJECT_TITLE} ({TITLE_STATUS})")
runpy.run_path(str(Path(__file__).with_name(VIEWS[view])), run_name="__page__")
