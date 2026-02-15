import os
import hashlib
import base64
from datetime import datetime, timedelta

import streamlit as st
import streamlit.components.v1 as components
from streamlit_js_eval import streamlit_js_eval

SESSION_DURATION = timedelta(hours=1)
PASSWORD = os.environ.get("APP_PASSWORD", "admin")
SECRET = os.environ.get("APP_SECRET", "default-secret")


def _make_token():
    expiry = str((datetime.now() + SESSION_DURATION).timestamp())
    sig = hashlib.sha256(f"{PASSWORD}{expiry}{SECRET}".encode()).hexdigest()
    raw = f"{expiry}:{sig}"
    return base64.b64encode(raw.encode()).decode()


def _verify_token(token):
    try:
        raw = base64.b64decode(token).decode()
        expiry_str, sig = raw.split(":", 1)
        if datetime.now().timestamp() > float(expiry_str):
            return False
        expected = hashlib.sha256(f"{PASSWORD}{expiry_str}{SECRET}".encode()).hexdigest()
        return sig == expected
    except Exception:
        return False


def check_auth():
    """Block the page if not authenticated. Call at the top of every page."""

    # Flush any pending token to localStorage
    if "pending_token" in st.session_state:
        token = st.session_state.pop("pending_token")
        components.html(
            f"<script>localStorage.setItem('auth_token', '{token}');</script>",
            height=0,
        )

    # Fast path: already verified in this session
    if st.session_state.get("authenticated"):
        return

    # Read token from browser localStorage
    token = streamlit_js_eval(
        js_expressions="localStorage.getItem('auth_token')",
        key="auth_read",
    )

    # 0 means JS hasn't loaded yet — wait
    if token == 0:
        st.stop()

    # Valid token found
    if token and _verify_token(token):
        st.session_state.authenticated = True
        st.rerun()

    # Show login form
    st.title("Login")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        if password == PASSWORD:
            st.session_state.authenticated = True
            st.session_state.pending_token = _make_token()
            st.rerun()
        else:
            st.error("Incorrect password.")
    st.stop()
