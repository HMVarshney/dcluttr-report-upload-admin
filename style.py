import streamlit as st

def apply_compact_style():
    st.markdown("""
    <style>
        /* Minimal top padding */
        .block-container {
            padding-top: 1rem;
            padding-bottom: 0.5rem;
            max-width: 100% !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }

        /* Hide top bar */
        [data-testid="stHeader"] {
            display: none !important;
        }

        /* Narrow sidebar, always visible */
        [data-testid="stSidebar"] {
            min-width: 9rem !important;
            max-width: 9rem !important;
            width: 9rem !important;
            transform: none !important;
        }
        [data-testid="stSidebar"] [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0rem;
        }

        /* Tight row spacing */
        [data-testid="column"] {
            padding-top: 0rem;
            padding-bottom: 0rem;
        }

        /* Compact buttons */
        .stButton > button {
            padding: 0.15rem 0.4rem;
            font-size: 0.8rem;
            min-height: 0;
        }

        /* Minimal gaps everywhere */
        [data-testid="stVerticalBlock"] > [style*="flex-direction: column"] > [data-testid="stVerticalBlock"] {
            gap: 0.1rem;
        }
        .main [data-testid="stVerticalBlock"] {
            gap: 0.15rem;
        }

        /* Tight headings */
        h1 {
            font-size: 1.5rem !important;
            margin-bottom: 0rem !important;
            padding-top: 0 !important;
        }
        h2, h3 {
            margin-top: 0.2rem !important;
            margin-bottom: 0rem !important;
        }

        /* Thin dividers */
        hr {
            margin-top: 0.2rem !important;
            margin-bottom: 0.2rem !important;
        }

        /* Compact expander */
        [data-testid="stExpander"] {
            margin-bottom: 0.2rem;
        }
        [data-testid="stExpander"] details summary {
            padding: 0.3rem 0.5rem;
        }
        [data-testid="stExpander"] details > div {
            padding-top: 0.2rem;
            padding-bottom: 0.2rem;
        }

        /* Compact caption */
        [data-testid="stCaptionContainer"] {
            margin-bottom: 0rem;
        }

        /* Compact text elements in table */
        [data-testid="column"] p,
        [data-testid="column"] [data-testid="stMarkdownContainer"] p {
            font-size: 0.85rem;
            margin-bottom: 0 !important;
            line-height: 1.3;
        }

        /* Compact JSON viewer */
        [data-testid="stJson"] {
            margin: 0 !important;
            padding: 0 !important;
        }
        [data-testid="stJson"] > div {
            font-size: 0.75rem;
        }

        /* Compact form inputs in expander */
        [data-testid="stExpander"] .stSelectbox,
        [data-testid="stExpander"] .stNumberInput,
        [data-testid="stExpander"] .stTextInput {
            margin-bottom: 0;
        }
        [data-testid="stExpander"] label {
            font-size: 0.8rem !important;
            margin-bottom: 0 !important;
        }
    </style>
    """, unsafe_allow_html=True)
