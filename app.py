"""
app.py — Home: Ongoing / Scheduled Flights as a clean table
"""
import sys, os
# Ensure project root is always on the path regardless of cwd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st

st.set_page_config(
    page_title="SkyWay Airline",
    page_icon="✈",
    layout="wide",
    initial_sidebar_state="expanded",
)

from styles  import inject_css
from sidebar import render_sidebar
from utils.db      import execute_query
from utils.helpers import fmt_datetime, fmt_currency

inject_css()
render_sidebar()

# ── Page title ─────────────────────────────────────────────────
st.markdown("""
<div class="page-title">
  <h1>✈ SKYWAY AIRLINE</h1>
  <p>Ongoing &amp; Scheduled Flights</p>
</div>
""", unsafe_allow_html=True)

# ── Quick filter bar ───────────────────────────────────────────
with st.expander("🔍 Filter Flights", expanded=False):
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1: src = st.text_input("Source City", placeholder="e.g. Mumbai")
    with fc2: dst = st.text_input("Destination", placeholder="e.g. Delhi")
    with fc3: airline_f = st.text_input("Airline Code", placeholder="e.g. 6E")
    with fc4: status_f  = st.selectbox("Status", ["All", "scheduled", "delayed", "cancelled", "completed"])

st.markdown("---")

# ── Build query ────────────────────────────────────────────────
q = """
    SELECT
        f.flight_no        AS "Flight No",
        f.flight_name      AS "Flight Name",
        a.airline_code     AS "Airline",
        f.source           AS "From",
        f.source_code      AS "From Code",
        f.destination      AS "To",
        f.destination_code AS "To Code",
        f.dep_time         AS "Departure",
        f.arr_time         AS "Arrival",
        f.duration         AS "Duration",
        f.total_seats      AS "Total Seats",
        f.seat_available         AS "Avail Seats",
        f.distance         AS "Distance (km)",
        f.status           AS "Status"
    FROM flights f
    JOIN airlines a ON f.airline_id = a.airline_id
    WHERE 1=1
"""
params = []
if src:       q += " AND LOWER(f.source)      LIKE %s"; params.append(f"%{src.lower()}%")
if dst:       q += " AND LOWER(f.destination) LIKE %s"; params.append(f"%{dst.lower()}%")
if airline_f: q += " AND a.airline_code = %s";          params.append(airline_f.upper())
if status_f != "All": q += " AND f.status = %s";        params.append(status_f)
q += " ORDER BY f.dep_time ASC"

# ── Fetch & render ─────────────────────────────────────────────
try:
    rows = execute_query(q, params)
except Exception as e:
    st.error(f"Database error: {e}")
    st.stop()

STATUS_PILL = {
    "scheduled": "pill-blue",
    "delayed":   "pill-yellow",
    "cancelled": "pill-red",
    "completed": "pill-gray",
}

if not rows:
    st.info("No flights match your filter.")
else:
    headers = ["Flight No", "Airline", "From", "To", "Departure", "Arrival",
               "Duration", "Total Seats", "Avail Seats", "Dist (km)", "Status"]
    th = "".join(f"<th>{h}</th>" for h in headers)

    trs = ""
    for r in rows:
        dep = fmt_datetime(r["Departure"])
        arr = fmt_datetime(r["Arrival"])
        pill_cls = STATUS_PILL.get(str(r["Status"]), "pill-gray")
        status_html = f'<span class="pill {pill_cls}">{r["Status"]}</span>'
        trs += f"""<tr>
          <td><b>{r["Flight No"]}</b></td>
          <td>{r["Airline"]}</td>
          <td>{r["From"]} <span style='color:#5a7fa8;font-size:.78rem;'>({r["From Code"]})</span></td>
          <td>{r["To"]} <span style='color:#5a7fa8;font-size:.78rem;'>({r["To Code"]})</span></td>
          <td>{dep}</td>
          <td>{arr}</td>
          <td>{r["Duration"] or "—"}</td>
          <td style='text-align:center;'>{r["Total Seats"]}</td>
          <td style='text-align:center;color:#5a7fa8;'>{r["Distance (km)"] or "—"}</td>
          <td style='text-align:center;color:{"#15803d" if int(r["Avail Seats"] or 0)>10 else "#b91c1c"};font-weight:700;'>{r["Avail Seats"]}</td>
          <td>{status_html}</td>
        </tr>"""

    st.markdown(f"""
    <div class="table-wrap">
      <table class="db-table">
        <thead><tr>{th}</tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    <p style="font-size:.78rem;color:#5a7fa8;margin-top:.3rem;">{len(rows)} flight(s) found</p>
    """, unsafe_allow_html=True)
