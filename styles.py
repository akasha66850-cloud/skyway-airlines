"""
styles.py — Safe CSS for Streamlit 1.35.
Rules that kill sidebar: ANY visibility/display:none on header, 
collapsedControl, or stSidebar itself.
This file contains ZERO such rules.
"""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── palette ───────────────────────────────────────────── */
:root {
  --blue:       #1a6faf;
  --blue-dark:  #0d4f82;
  --blue-light: #dbeafe;
  --blue-pale:  #f0f7ff;
  --white:      #ffffff;
  --text:       #0d2b45;
  --text-mid:   #2c5282;
  --text-muted: #5a7fa8;
  --border:     #b3d4ef;
  --row-alt:    #f4f9ff;
}

/* ── base ──────────────────────────────────────────────── */
html, body, [data-testid="stAppViewContainer"] {
  font-family: 'Inter', sans-serif !important;
  background: var(--white) !important;
  color: var(--text) !important;
}
[data-testid="stMainBlockContainer"] {
  padding: 1.5rem 2rem 3rem !important;
  max-width: 100% !important;
}

/* ── hide ONLY hamburger menu & footer — NOT header, NOT collapsedControl ── */
#MainMenu { visibility: hidden !important; }
footer    { visibility: hidden !important; }

/* ── hide Streamlit's auto page-list inside sidebar ────── */
/* Use showSidebarNavigation=false in config.toml instead  */
[data-testid="stSidebarNav"]              { display: none !important; }
[data-testid="stSidebarNavItems"]         { display: none !important; }
[data-testid="stSidebarNavSeparator"]     { display: none !important; }
[data-testid="stSidebarNavLinkContainer"] { display: none !important; }

/* ── sidebar background & border ───────────────────────── */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div,
[data-testid="stSidebar"] > div > div {
  background-color: #1a6faf !important;
}
[data-testid="stSidebar"] {
  border-right: 3px solid #0d4f82 !important;
}

/* ── sidebar text ──────────────────────────────────────── */
[data-testid="stSidebarUserContent"] p,
[data-testid="stSidebarUserContent"] span,
[data-testid="stSidebarUserContent"] div,
[data-testid="stSidebarUserContent"] label {
  color: #ffffff !important;
}

/* ── sidebar page-link items ───────────────────────────── */
[data-testid="stSidebar"] a[data-testid="stPageLink"] {
  color: rgba(255,255,255,.88) !important;
  border-radius: 6px !important;
  padding: .45rem .9rem !important;
  margin: 2px 8px !important;
  display: flex !important;
  text-decoration: none !important;
  font-size: .875rem !important;
  border: 1px solid transparent !important;
  transition: background .15s !important;
}
[data-testid="stSidebar"] a[data-testid="stPageLink"]:hover {
  background: rgba(255,255,255,.18) !important;
  border-color: rgba(255,255,255,.3) !important;
  color: #fff !important;
}
[data-testid="stSidebar"] a[data-testid="stPageLink"][aria-current="page"] {
  background: rgba(255,255,255,.25) !important;
  border-color: rgba(255,255,255,.5) !important;
  color: #fff !important;
  font-weight: 700 !important;
}

/* ── sidebar divider ───────────────────────────────────── */
[data-testid="stSidebar"] hr {
  border-color: rgba(255,255,255,.2) !important;
  margin: .3rem .7rem !important;
}

/* ── headings ──────────────────────────────────────────── */
h1 { font-size:1.5rem !important;  font-weight:700 !important; color:#0d4f82 !important; margin-bottom:.2rem !important; }
h2 { font-size:1.15rem !important; font-weight:700 !important; color:#0d4f82 !important; margin-bottom:.1rem !important; }
h3 { font-size:1rem !important;    font-weight:600 !important; color:#1a6faf !important; margin-bottom:.1rem !important; }

/* ── buttons ───────────────────────────────────────────── */
.stButton > button,
.stFormSubmitButton > button {
  background: #1a6faf !important;
  color: #fff !important;
  border: none !important;
  border-radius: 6px !important;
  font-weight: 600 !important;
  padding: .5rem 1.4rem !important;
  font-size: .875rem !important;
  cursor: pointer !important;
  transition: background .18s !important;
}
.stButton > button:hover,
.stFormSubmitButton > button:hover { background: #0d4f82 !important; }
.stButton > button:disabled { opacity: .45 !important; }

/* ── inputs ────────────────────────────────────────────── */
.stTextInput > div > div,
.stNumberInput > div > div,
.stSelectbox > div > div,
.stDateInput > div > div {
  background: #fff !important;
  border: 1.5px solid #b3d4ef !important;
  border-radius: 6px !important;
}
.stTextInput > div > div:focus-within,
.stNumberInput > div > div:focus-within {
  border-color: #1a6faf !important;
  box-shadow: 0 0 0 3px rgba(26,111,175,.12) !important;
}

/* ── form container ────────────────────────────────────── */
[data-testid="stForm"] {
  background: #f0f7ff !important;
  border: 1.5px solid #b3d4ef !important;
  border-radius: 10px !important;
  padding: 1.2rem 1.4rem !important;
}

/* ── tabs ──────────────────────────────────────────────── */
[data-testid="stTabs"] [role="tablist"] { border-bottom: 2px solid #dbeafe !important; }
[data-testid="stTabs"] [role="tab"] { font-size:.88rem !important; font-weight:600 !important; color:#5a7fa8 !important; padding:.5rem 1.2rem !important; border-radius:6px 6px 0 0 !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { color:#1a6faf !important; background:#f0f7ff !important; border-bottom:2px solid #1a6faf !important; }

/* ── metrics ───────────────────────────────────────────── */
[data-testid="metric-container"] { background:#f0f7ff !important; border:1.5px solid #b3d4ef !important; border-radius:8px !important; padding:.9rem 1.1rem !important; }
[data-testid="stMetricValue"] { color:#1a6faf !important; font-weight:700 !important; }
[data-testid="stMetricLabel"] { color:#5a7fa8 !important; font-size:.75rem !important; font-weight:600 !important; text-transform:uppercase !important; }

/* ── expander ──────────────────────────────────────────── */
[data-testid="stMainBlockContainer"] [data-testid="stExpander"] { background:#f0f7ff !important; border:1.5px solid #b3d4ef !important; border-radius:8px !important; }

/* ── divider ───────────────────────────────────────────── */
hr { border:none !important; border-top:1.5px solid #dbeafe !important; margin:1rem 0 !important; }

/* ── scrollbar ─────────────────────────────────────────── */
::-webkit-scrollbar { width:5px; height:5px; }
::-webkit-scrollbar-track { background:#f0f7ff; }
::-webkit-scrollbar-thumb { background:#b3d4ef; border-radius:3px; }

/* ══════════════════════════════════════════════════════
   TABLE STYLES
══════════════════════════════════════════════════════ */
.db-table { width:100%; border-collapse:collapse; font-size:.875rem; }
.db-table thead tr { background:#1a6faf; }
.db-table thead th { padding:.65rem .9rem; text-align:left; color:#fff; font-weight:600; font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; white-space:nowrap; }
.db-table tbody tr:nth-child(even) { background:#f4f9ff; }
.db-table tbody tr:nth-child(odd)  { background:#fff; }
.db-table tbody tr:hover           { background:#dbeafe; }
.db-table tbody td { padding:.6rem .9rem; color:#0d2b45; border-bottom:1px solid #dbeafe; vertical-align:middle; }
.db-table tbody tr:last-child td   { border-bottom:none; }
.table-wrap { border:1.5px solid #b3d4ef; border-radius:8px; overflow:hidden; margin-bottom:1rem; }

/* pills */
.pill { display:inline-block; padding:.18rem .65rem; border-radius:999px; font-size:.72rem; font-weight:700; text-transform:capitalize; white-space:nowrap; }
.pill-blue   { background:#dbeafe; color:#1a6faf; }
.pill-green  { background:#dcfce7; color:#15803d; }
.pill-red    { background:#fee2e2; color:#b91c1c; }
.pill-yellow { background:#fef9c3; color:#92400e; }
.pill-gray   { background:#f1f5f9; color:#475569; }

/* section head */
.section-head { background:#1a6faf; color:#fff; font-size:.72rem; font-weight:700; text-transform:uppercase; letter-spacing:.09em; padding:.4rem .9rem; border-radius:6px 6px 0 0; }

/* page title */
.page-title { border-left:5px solid #1a6faf; padding-left:.9rem; margin-bottom:1.2rem; }
.page-title h1 { margin:0 0 2px !important; }
.page-title p  { margin:0; font-size:.85rem; color:#5a7fa8; }
</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)
