import json
from collections import defaultdict
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import os
os.environ.setdefault("RUN_MIGRATIONS", "false")

from sqlalchemy import func

from ads_automation_db import Session
from ads_automation_db.models import ReportUploadBrandConfig, ReportUploadBrandReport, Brand
from ads_automation_db.enums import Platform

from style import apply_compact_style
from auth import check_auth
from utils import format_ist

st.set_page_config(page_title="Brand Configs", layout="wide")
apply_compact_style()
check_auth()
st.title("Brand Configs")
st.caption("Login configurations per brand (unique on brand_id, email, role)")

PLATFORM_OPTIONS = [p.value for p in Platform]


def load_configs(platform_filter=None, brand_id_filter=None, search_text=None):
    with Session() as session:
        report_count = (
            func.count(ReportUploadBrandReport.id).label("report_count")
        )
        query = (
            session.query(ReportUploadBrandConfig, Brand.brand_name, report_count)
            .outerjoin(Brand, ReportUploadBrandConfig.brand_id == Brand.id)
            .outerjoin(ReportUploadBrandReport, ReportUploadBrandConfig.id == ReportUploadBrandReport.config_id)
            .group_by(ReportUploadBrandConfig.id, Brand.brand_name)
        )
        if platform_filter:
            query = query.filter(ReportUploadBrandConfig.platform == platform_filter)
        if brand_id_filter:
            query = query.filter(ReportUploadBrandConfig.brand_id == brand_id_filter)
        if search_text:
            query = query.filter(
                ReportUploadBrandConfig.email.ilike(f"%{search_text}%")
            )
        rows = query.order_by(ReportUploadBrandConfig.id).all()
        return [
            {
                "id": c.id,
                "platform": c.platform,
                "brand_id": c.brand_id,
                "brand_name": brand_name or "",
                "email": c.email,
                "role": c.role,
                "account_selection": c.account_selection,
                "params": c.params,
                "report_count": rcount,
                "created_at": format_ist(c.created_at),
                "updated_at": format_ist(c.updated_at),
            }
            for c, brand_name, rcount in rows
        ]


@st.dialog("Edit Config")
def edit_config_dialog(config):
    with st.form("edit_config"):
        col1, col2 = st.columns(2)
        with col1:
            edit_platform = st.selectbox(
                "Platform",
                PLATFORM_OPTIONS,
                index=PLATFORM_OPTIONS.index(config["platform"]) if config["platform"] in PLATFORM_OPTIONS else 0,
            )
            edit_brand_id = st.number_input("Brand ID", value=config["brand_id"], min_value=1, step=1)
            edit_email = st.text_input("Email", value=config["email"])
        with col2:
            edit_role = st.text_input("Role", value=config["role"])
            edit_account_selection_str = st.text_area(
                "Account Selection (JSON)",
                value=json.dumps(config["account_selection"], indent=2) if config["account_selection"] else "{}",
                height=100,
            )
            edit_params_str = st.text_area(
                "Params (JSON)",
                value=json.dumps(config["params"], indent=2) if config["params"] else "{}",
                height=100,
            )

        if st.form_submit_button("Save Changes"):
            try:
                edit_account_selection = json.loads(edit_account_selection_str) if edit_account_selection_str.strip() else None
                edit_params = json.loads(edit_params_str) if edit_params_str.strip() else None
            except json.JSONDecodeError:
                st.error("Invalid JSON.")
                return

            with Session() as session:
                obj = session.get(ReportUploadBrandConfig, config["id"])
                obj.platform = edit_platform
                obj.brand_id = edit_brand_id
                obj.email = edit_email
                obj.role = edit_role
                obj.account_selection = edit_account_selection
                obj.params = edit_params
                session.commit()
            st.rerun()


@st.dialog("Delete Config")
def delete_config_dialog(config):
    from ads_automation_db.models import ReportUploadBrandReport
    with Session() as session:
        report_count = session.query(ReportUploadBrandReport).filter(
            ReportUploadBrandReport.config_id == config["id"]
        ).count()

    if report_count > 0:
        st.error(
            f"Cannot delete config **#{config['id']}** — it has **{report_count} report(s)**.\n\n"
            "Delete all associated reports first."
        )
        if st.button("OK", use_container_width=True):
            st.rerun()
    else:
        st.warning(f"Delete config **#{config['id']}** ({config['platform']} / {config['email']})?")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Cancel", use_container_width=True):
                st.rerun()
        with col2:
            if st.button("Delete", type="primary", use_container_width=True):
                with Session() as session:
                    obj = session.get(ReportUploadBrandConfig, config["id"])
                    if obj:
                        session.delete(obj)
                        session.commit()
                st.rerun()


# --- Load brands for filter dropdown ---
def load_brands():
    with Session() as session:
        brands = session.query(Brand).order_by(Brand.brand_name).all()
        return {f"{b.brand_name or '(unnamed)'} (ID: {b.id})": b.id for b in brands}

brand_options = load_brands()
brand_labels = [""] + list(brand_options.keys())

# --- Read filters from URL query params ---
qp = st.query_params
qp_platform = qp.get("platform", "")
qp_brand = qp.get("brand", "")
qp_search = qp.get("q", "")
qp_view = qp.get("view", st.session_state.get("last_view", "brand"))

# --- Filters ---
with st.expander("Filters", expanded=True):
    fcol1, fcol2, fcol3 = st.columns(3)
    with fcol1:
        platform_options = [""] + PLATFORM_OPTIONS
        filter_platform = st.selectbox(
            "Platform", platform_options,
            index=platform_options.index(qp_platform) if qp_platform in platform_options else 0,
        )
    with fcol2:
        selected_brand = st.selectbox(
            "Brand", brand_labels,
            index=brand_labels.index(qp_brand) if qp_brand in brand_labels else 0,
        )
        filter_brand_id = brand_options[selected_brand] if selected_brand else None
    with fcol3:
        search_text = st.text_input("Search (email)", value=qp_search)

# --- Sync filters to URL query params ---
new_qp = {}
if filter_platform:
    new_qp["platform"] = filter_platform
if selected_brand:
    new_qp["brand"] = selected_brand
if search_text.strip():
    new_qp["q"] = search_text.strip()

# --- View toggle + Toolbar ---
view_col, _, reload_col = st.columns([2, 7, 0.4])
view_options = ["Flat", "By Brand"]
current_view = view_col.radio(
    "View", view_options, horizontal=True, label_visibility="collapsed",
    index=1 if qp_view == "brand" else 0,
)
new_qp["view"] = "brand" if current_view == "By Brand" else "flat"
st.session_state["last_view"] = new_qp["view"]

st.query_params.update(new_qp)
for key in ["platform", "brand", "q", "view"]:
    if key not in new_qp and key in st.query_params:
        del st.query_params[key]

if reload_col.button(":material/refresh:"):
    st.rerun()

configs = load_configs(
    platform_filter=filter_platform or None,
    brand_id_filter=filter_brand_id,
    search_text=search_text.strip() or None,
)

if not configs:
    st.info("No brand configs found.")
    st.stop()


def render_config_row(c, cols):
    """Render a single config row into the given columns."""
    cols[0].write(c["id"])
    cols[1].write(c["platform"])
    cols[2].write(c["email"])
    cols[3].write(c["role"])
    if c["params"]:
        cols[4].json(c["params"], expanded=False)
    else:
        cols[4].write("—")
    if cols[5].button(":material/edit:", key=f"edit_{c['id']}"):
        edit_config_dialog(c)
    if cols[6].button(":material/delete:", key=f"del_{c['id']}"):
        delete_config_dialog(c)
    report_label = f"Reports ({c['report_count']})" if c["report_count"] else "Reports"
    if cols[7].button(report_label, key=f"reports_{c['id']}"):
        st.session_state["filter_config_id"] = c["id"]
        st.switch_page("pages/2_Brand_Reports.py")


if current_view == "Flat":
    # --- Flat table ---
    header_cols = st.columns([0.3, 0.8, 0.5, 1, 1.3, 0.5, 2, 0.3, 0.3, 0.8])
    for col, h in zip(header_cols, ["ID", "Platform", "Brand", "Brand Name", "Email", "Role", "Params", "", "", ""]):
        col.markdown(f"**{h}**")
    st.divider()

    for c in configs:
        cols = st.columns([0.3, 0.8, 0.5, 1, 1.3, 0.5, 2, 0.3, 0.3, 0.8])
        cols[0].write(c["id"])
        cols[1].write(c["platform"])
        cols[2].write(c["brand_id"])
        cols[3].write(c["brand_name"])
        cols[4].write(c["email"])
        cols[5].write(c["role"])
        if c["params"]:
            cols[6].json(c["params"], expanded=False)
        else:
            cols[6].write("—")
        if cols[7].button(":material/edit:", key=f"edit_{c['id']}"):
            edit_config_dialog(c)
        if cols[8].button(":material/delete:", key=f"del_{c['id']}"):
            delete_config_dialog(c)
        report_label = f"Reports ({c['report_count']})" if c["report_count"] else "Reports"
        if cols[9].button(report_label, key=f"reports_{c['id']}"):
            st.session_state["filter_config_id"] = c["id"]
            st.switch_page("pages/2_Brand_Reports.py")

else:
    # --- Grouped by brand ---
    COL_SPEC = [0.3, 0.8, 1.3, 0.5, 2.2, 0.3, 0.3, 0.8]
    header_cols = st.columns(COL_SPEC)
    for col, h in zip(header_cols, ["ID", "Platform", "Email", "Role", "Params", "", "", ""]):
        col.markdown(f"**{h}**")
    st.divider()

    if "expanded_brands" not in st.session_state:
        st.session_state.expanded_brands = set()

    grouped = defaultdict(list)
    for c in configs:
        key = (c["brand_id"], c["brand_name"])
        grouped[key].append(c)

    for (brand_id, brand_name), brand_configs in grouped.items():
        is_expanded = brand_id in st.session_state.expanded_brands
        label = f"{brand_name}" if brand_name else f"Brand {brand_id}"
        platforms = ", ".join(sorted(set(c["platform"] for c in brand_configs)))
        icon = ":material/expand_less:" if is_expanded else ":material/expand_more:"

        # Brand group row
        cols = st.columns(COL_SPEC)
        if cols[0].button(icon, key=f"toggle_{brand_id}"):
            if is_expanded:
                st.session_state.expanded_brands.discard(brand_id)
            else:
                st.session_state.expanded_brands.add(brand_id)
            st.rerun()
        cols[1].markdown(f"**{label}** (ID: {brand_id})")
        cols[2].markdown(f"*{platforms}*")
        cols[3].write(f"{len(brand_configs)} configs")

        # Child rows
        if is_expanded:
            for c in brand_configs:
                child_cols = st.columns(COL_SPEC)
                child_cols[0].write("")
                render_config_row(c, child_cols)
            st.divider()
