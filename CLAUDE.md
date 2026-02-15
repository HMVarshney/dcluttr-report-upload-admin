# report-upload-admin

Streamlit CRUD web app for managing `report_upload_brand_configs` and `report_upload_brand_reports` tables.

## Project Structure

```
report-upload-admin/
├── app.py                    # Main Streamlit app (home page)
├── auth.py                   # Password auth with browser localStorage persistence (1hr token)
├── style.py                  # Shared compact CSS styling (hidden topbar, always-visible sidebar)
├── utils.py                  # Utilities (IST timestamp formatting)
├── pages/
│   ├── 0_Create_Config.py    # Create config + optional reports together
│   ├── 1_Brand_Configs.py    # List/edit/delete configs, navigate to reports
│   └── 2_Brand_Reports.py    # List/edit/delete reports (filterable by config)
├── requirements.txt          # Dependencies
├── .env.example              # Environment variable template
└── CLAUDE.md                 # This file
```

## Database Tables

- **report_upload_brand_configs**: Login configurations per brand (unique on brand_id, email, role). Fields: platform, brand_id, email, role, account_selection (JSONB), params (JSONB).
- **report_upload_brand_reports**: Reports to download per brand config. Fields: config_id (FK), report_type, params (JSONB).
- **brands**: External table (id, brand_name) — joined for display, not managed by this app.
- Relationship: Config 1 → Many Reports (CASCADE delete)

## Dependencies

- `ads-automation-db` package for SQLAlchemy models (`ReportUploadBrandConfig`, `ReportUploadBrandReport`, `Brand`) and session management.
- `streamlit-js-eval` for reading browser localStorage (auth token persistence).
- Set `RUN_MIGRATIONS=false` — this app does not run migrations.

## Environment Variables

```
DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS  # Database connection
DEV_MODE=true                                  # Disables SSL in dev
RUN_MIGRATIONS=false                           # Must be false for this app
APP_PASSWORD=changeme                          # Login password (default: "admin")
APP_SECRET=your-secret                         # Token signing secret (default: "default-secret")
```

## Running

```bash
pip install -r requirements.txt
cp .env.example .env  # Fill in DB credentials and APP_PASSWORD
streamlit run app.py
```

## Key Features

### Authentication
- Password-protected via `APP_PASSWORD` env var.
- Token stored in browser localStorage, valid for 1 hour.
- HMAC-signed token (SHA-256) with `APP_SECRET` for tamper resistance.
- `check_auth()` called at the top of every page.

### Brand Configs Page (`1_Brand_Configs.py`)
- Two views: **Flat** (full table) and **By Brand** (grouped/expandable). Default: By Brand.
- View preference remembered across page navigations via `st.session_state`.
- Filters: platform (selectbox), brand (dropdown from brands table), email (text search).
- All filters and view mode persisted in URL via `st.query_params`.
- Report count shown on each config's Reports button.
- Delete blocked if config has associated reports.
- Inline edit/delete via `@st.dialog` modals, icon buttons (`:material/edit:`, `:material/delete:`).

### Create Config Page (`0_Create_Config.py`)
- Combined form: config details + optional report rows.
- Brand selector dropdown (loaded from brands table).
- Email validation (regex).
- Dynamic add/remove report rows via session state.

### Brand Reports Page (`2_Brand_Reports.py`)
- Filterable by config_id (navigated from configs page or via URL `?config_id=`).
- Shows "Back to Configs" button when filtered.
- Edit dialog allows changing config assignment, report type, and params.

### UI/Styling (`style.py`)
- Compact layout: reduced spacing, gaps, font sizes.
- Top header bar hidden, sidebar always visible (9rem width).
- JSONB fields displayed with `st.json(expanded=False)`.
- Timestamps formatted in IST (UTC+5:30) via `utils.py`.
