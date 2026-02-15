import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import os
os.environ.setdefault("RUN_MIGRATIONS", "false")

st.set_page_config(
    page_title="Report Upload Admin",
    page_icon=":card_file_box:",
    layout="wide",
)

from style import apply_compact_style
from auth import check_auth

apply_compact_style()
check_auth()

st.title("Report Upload Admin")
st.markdown(
    """
    Manage brand login configurations and report download settings.

    Use the sidebar to navigate:
    - **Brand Configs** — Login configurations per brand (platform, email, role)
    - **Brand Reports** — Reports to download for each brand config
    """
)
