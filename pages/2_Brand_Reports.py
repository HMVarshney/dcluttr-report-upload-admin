import json
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import os
os.environ.setdefault("RUN_MIGRATIONS", "false")

from ads_automation_db import Session
from ads_automation_db.models import ReportUploadBrandConfig, ReportUploadBrandReport, Brand

from style import apply_compact_style
from auth import check_auth
from utils import format_ist

st.set_page_config(page_title="Brand Reports", layout="wide")
apply_compact_style()
check_auth()

# --- Check if navigated from a specific config (session state or URL) ---
filter_config_id = st.session_state.pop("filter_config_id", None)
if not filter_config_id:
    qp_config = st.query_params.get("config_id", "")
    if qp_config.isdigit():
        filter_config_id = int(qp_config)
filter_config = None

if filter_config_id:
    with Session() as session:
        row = (
            session.query(ReportUploadBrandConfig, Brand.brand_name)
            .outerjoin(Brand, ReportUploadBrandConfig.brand_id == Brand.id)
            .filter(ReportUploadBrandConfig.id == filter_config_id)
            .first()
        )
        if row:
            c, brand_name = row
            filter_config = {
                "id": c.id, "platform": c.platform,
                "email": c.email, "brand_id": c.brand_id,
                "brand_name": brand_name or "",
            }

# --- Sync config_id filter to URL ---
if filter_config:
    st.query_params["config_id"] = str(filter_config["id"])
    if st.button("← Back to Configs"):
        del st.query_params["config_id"]
        st.switch_page("pages/1_Brand_Configs.py")
    st.title(f"Reports for Config #{filter_config['id']}")
    st.caption(f"{filter_config['platform']} / {filter_config['email']} — {filter_config['brand_name']} (brand {filter_config['brand_id']})")
else:
    if "config_id" in st.query_params:
        del st.query_params["config_id"]
    st.title("All Brand Reports")
    st.caption("Reports to download for each brand config")


def load_configs():
    with Session() as session:
        rows = (
            session.query(ReportUploadBrandConfig, Brand.brand_name)
            .outerjoin(Brand, ReportUploadBrandConfig.brand_id == Brand.id)
            .order_by(ReportUploadBrandConfig.id)
            .all()
        )
        return [
            {
                "id": c.id, "platform": c.platform, "email": c.email,
                "brand_id": c.brand_id, "brand_name": brand_name or "",
            }
            for c, brand_name in rows
        ]


def load_reports(config_id=None):
    with Session() as session:
        query = (
            session.query(ReportUploadBrandReport, ReportUploadBrandConfig, Brand.brand_name)
            .join(ReportUploadBrandConfig)
            .outerjoin(Brand, ReportUploadBrandConfig.brand_id == Brand.id)
        )
        if config_id:
            query = query.filter(ReportUploadBrandReport.config_id == config_id)
        rows = query.order_by(ReportUploadBrandReport.id).all()
        return [
            {
                "id": r.id,
                "config_id": r.config_id,
                "config_label": f"{cfg.platform} / {cfg.email} — {brand_name or ''} (brand {cfg.brand_id})",
                "report_type": r.report_type,
                "params": r.params,
                "created_at": format_ist(r.created_at),
            }
            for r, cfg, brand_name in rows
        ]


def _rerun_with_filter():
    if filter_config:
        st.query_params["config_id"] = str(filter_config["id"])
    st.rerun()


@st.dialog("Edit Report")
def edit_report_dialog(report, all_configs, fixed_config=None):
    with st.form("edit_report"):
        if fixed_config:
            label = f"ID {fixed_config['id']} — {fixed_config['platform']} / {fixed_config['email']} — {fixed_config['brand_name']} (brand {fixed_config['brand_id']})"
            st.text_input("Config", value=label, disabled=True)
            edit_config_id = fixed_config["id"]
        else:
            config_labels = {
                f"ID {c['id']} — {c['platform']} / {c['email']} — {c['brand_name']} (brand {c['brand_id']})": c["id"]
                for c in all_configs
            }
            current_index = list(config_labels.values()).index(report["config_id"]) if report["config_id"] in config_labels.values() else 0
            selected_label = st.selectbox("Config", list(config_labels.keys()), index=current_index)
            edit_config_id = config_labels[selected_label]

        edit_report_type = st.text_input("Report Type", value=report["report_type"])
        edit_params_str = st.text_area(
            "Params (JSON)",
            value=json.dumps(report["params"], indent=2) if report["params"] else "{}",
            height=100,
        )

        if st.form_submit_button("Save Changes"):
            try:
                edit_params = json.loads(edit_params_str) if edit_params_str.strip() else None
            except json.JSONDecodeError:
                st.error("Invalid JSON.")
                return

            with Session() as session:
                obj = session.get(ReportUploadBrandReport, report["id"])
                obj.config_id = edit_config_id
                obj.report_type = edit_report_type
                obj.params = edit_params
                session.commit()
            _rerun_with_filter()


@st.dialog("Delete Report")
def delete_report_dialog(report):
    st.warning(f"Delete report **#{report['id']}** (type: {report['report_type']})?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Cancel", use_container_width=True):
            _rerun_with_filter()
    with col2:
        if st.button("Delete", type="primary", use_container_width=True):
            with Session() as session:
                obj = session.get(ReportUploadBrandReport, report["id"])
                if obj:
                    session.delete(obj)
                    session.commit()
            _rerun_with_filter()


# --- Toolbar ---
configs = load_configs()

_, col_reload = st.columns([9, 0.4])
if col_reload.button(":material/refresh:"):
    _rerun_with_filter()

active_config_id = filter_config["id"] if filter_config else None
reports = load_reports(config_id=active_config_id)

if not reports:
    st.info("No reports found.")
    st.stop()

# --- Table header ---
if filter_config:
    header_cols = st.columns([0.3, 1.2, 2.5, 1.5, 0.3, 0.3])
    headers = ["ID", "Report Type", "Params", "Created At", "", ""]
else:
    header_cols = st.columns([0.3, 1.5, 1, 2.2, 1.2, 0.3, 0.3])
    headers = ["ID", "Config", "Report Type", "Params", "Created At", "", ""]

for col, h in zip(header_cols, headers):
    col.markdown(f"**{h}**")

st.divider()

# --- Table rows ---
for r in reports:
    if filter_config:
        cols = st.columns([0.3, 1.2, 2.5, 1.5, 0.3, 0.3])
        cols[0].write(r["id"])
        cols[1].write(r["report_type"])
        if r["params"]:
            cols[2].json(r["params"], expanded=False)
        else:
            cols[2].write("—")
        cols[3].write(r["created_at"])
        if cols[4].button(":material/edit:", key=f"edit_{r['id']}"):
            edit_report_dialog(r, configs, fixed_config=filter_config)
        if cols[5].button(":material/delete:", key=f"del_{r['id']}"):
            delete_report_dialog(r)
    else:
        cols = st.columns([0.3, 1.5, 1, 2.2, 1.2, 0.3, 0.3])
        cols[0].write(r["id"])
        cols[1].write(r["config_label"])
        cols[2].write(r["report_type"])
        if r["params"]:
            cols[3].json(r["params"], expanded=False)
        else:
            cols[3].write("—")
        cols[4].write(r["created_at"])
        if cols[5].button(":material/edit:", key=f"edit_{r['id']}"):
            edit_report_dialog(r, configs)
        if cols[6].button(":material/delete:", key=f"del_{r['id']}"):
            delete_report_dialog(r)
