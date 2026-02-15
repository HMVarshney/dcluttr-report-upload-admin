import json
import re
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import os
os.environ.setdefault("RUN_MIGRATIONS", "false")

from ads_automation_db import Session
from ads_automation_db.models import ReportUploadBrandConfig, ReportUploadBrandReport, Brand
from ads_automation_db.enums import Platform

from style import apply_compact_style
from auth import check_auth

st.set_page_config(page_title="Create Config", layout="wide")
apply_compact_style()
check_auth()
st.title("Create Config")
st.caption("Create a brand login config with optional reports")

PLATFORM_OPTIONS = [p.value for p in Platform]
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def load_brands():
    with Session() as session:
        brands = session.query(Brand).order_by(Brand.brand_name).all()
        return {f"{b.brand_name or '(unnamed)'} (ID: {b.id})": b.id for b in brands}


brand_options = load_brands()

# Track number of report rows
if "report_count" not in st.session_state:
    st.session_state.report_count = 0

# --- Add/Remove report buttons (outside form so they can rerun) ---
st.subheader("Reports (optional)")
col_add, col_remove, _ = st.columns([1, 1, 6])
if col_add.button("Add Report", icon=":material/add:"):
    st.session_state.report_count += 1
    st.rerun()
if st.session_state.report_count > 0 and col_remove.button("Remove Last", icon=":material/remove:"):
    st.session_state.report_count -= 1
    st.rerun()

with st.form("create_config_form"):
    st.subheader("Config Details")
    col1, col2 = st.columns(2)
    with col1:
        platform = st.selectbox("Platform", PLATFORM_OPTIONS)
        selected_brand = st.selectbox("Brand", list(brand_options.keys()))
        email = st.text_input("Email")
    with col2:
        role = st.text_input("Role")
        account_selection_str = st.text_area(
            "Account Selection (JSON)", value="{}", height=100
        )
        config_params_str = st.text_area("Config Params (JSON)", value="{}", height=100)

    report_entries = []
    if st.session_state.report_count > 0:
        st.divider()
        st.subheader("Reports")
        for i in range(st.session_state.report_count):
            st.markdown(f"**Report {i + 1}**")
            rcol1, rcol2 = st.columns(2)
            with rcol1:
                rtype = st.text_input("Report Type", key=f"rtype_{i}")
            with rcol2:
                rparams = st.text_area("Params (JSON)", value="{}", height=68, key=f"rparams_{i}")
            report_entries.append((rtype, rparams))

    submitted = st.form_submit_button("Create", icon=":material/add:")

if submitted:
    if not email or not role:
        st.error("Email and Role are required.")
        st.stop()

    if not EMAIL_REGEX.match(email):
        st.error("Please enter a valid email address.")
        st.stop()

    brand_id = brand_options[selected_brand]

    try:
        account_selection = json.loads(account_selection_str) if account_selection_str.strip() else None
        config_params = json.loads(config_params_str) if config_params_str.strip() else None
    except json.JSONDecodeError:
        st.error("Invalid JSON in Account Selection or Config Params.")
        st.stop()

    parsed_reports = []
    for i, (rtype, rparams_str) in enumerate(report_entries):
        if not rtype:
            continue
        try:
            rparams = json.loads(rparams_str) if rparams_str.strip() else None
        except json.JSONDecodeError:
            st.error(f"Invalid JSON in Report {i + 1} Params.")
            st.stop()
        parsed_reports.append({"report_type": rtype, "params": rparams})

    with Session() as session:
        config = ReportUploadBrandConfig(
            platform=platform,
            brand_id=brand_id,
            email=email,
            role=role,
            account_selection=account_selection,
            params=config_params,
        )
        session.add(config)
        session.flush()

        for rpt in parsed_reports:
            report = ReportUploadBrandReport(
                config_id=config.id,
                report_type=rpt["report_type"],
                params=rpt["params"],
            )
            session.add(report)

        session.commit()
        created_id = config.id

    st.session_state.report_count = 0
    st.success(f"Config #{created_id} created with {len(parsed_reports)} report(s).")
