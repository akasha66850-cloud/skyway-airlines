"""pages/5_Tickets.py — Tickets table (all bookings)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query
from utils.helpers import fmt_datetime, fmt_currency

st.set_page_config(page_title="Tickets · SkyWay", page_icon="🎫", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>🎫 Tickets</h1><p>Table: <code>tickets</code></p></div>', unsafe_allow_html=True)

# Filters
with st.expander("🔍 Filter", expanded=False):
    fc1,fc2,fc3 = st.columns(3)
    with fc1: f_flight = st.text_input("Flight No", placeholder="e.g. 6E-201")
    with fc2: f_status = st.selectbox("Status", ["All","confirmed","cancelled","pending"])
    with fc3: f_user   = st.text_input("Passenger Name", placeholder="search name")

q = """
    SELECT 
        t.pnr_no, 
        t.user_id, 
        CONCAT(u.f_name, ' ', u.l_name) AS passenger_db_name,
        t.passenger_name, 
        t.passenger_age, 
        t.passenger_gender,
        t.flight_no, 
        c.class_type, 
        t.seat_no, 
        t.travel_date,
        t.date_time AS booked_at, 
        t.status
    FROM tickets t
    JOIN users u   ON t.user_id  = u.user_id
    JOIN classes c ON t.class_id = c.class_id
    WHERE 1=1
"""
params = []
if f_flight: q += " AND t.flight_no LIKE %s"; params.append(f"%{f_flight}%")
if f_status != "All": q += " AND t.status=%s"; params.append(f_status)
if f_user:   q += " AND t.passenger_name LIKE %s"; params.append(f"%{f_user}%")
q += " ORDER BY t.date_time DESC"

try:
    rows = execute_query(q, params)
except Exception as e:
    st.error(f"DB error: {e}"); st.stop()

SPELL = {"confirmed":"pill-green","cancelled":"pill-red","pending":"pill-yellow"}
labels = ["PNR","User ID","Passenger","Age","Gender","Flight","Class","Seat","Travel Date","Booked At","Status"]
th = "".join(f"<th>{l}</th>" for l in labels)
trs = ""
for r in rows:
    sp = SPELL.get(str(r["status"]),"pill-gray")
    trs += f"""<tr>
      <td><b>{r["pnr_no"]}</b></td>
      <td>{r["user_id"]}</td>
      <td>{r["passenger_name"]}</td>
      <td style='text-align:center'>{r["passenger_age"] or "—"}</td>
      <td>{r["passenger_gender"] or "—"}</td>
      <td>{r["flight_no"]}</td>
      <td>{r["class_type"]}</td>
      <td>{r["seat_no"]}</td>
      <td>{str(r["travel_date"])}</td>
      <td>{fmt_datetime(r["booked_at"])}</td>
      <td><span class="pill {sp}">{r["status"]}</span></td>
    </tr>"""
st.markdown(f'<div class="table-wrap"><table class="db-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>', unsafe_allow_html=True)
st.caption(f"{len(rows)} ticket rows")
