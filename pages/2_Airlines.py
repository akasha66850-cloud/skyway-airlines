"""pages/2_Airlines.py — Airlines table"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query

st.set_page_config(page_title="Airlines · SkyWay", page_icon="🏢", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>🏢 Airlines</h1><p>Table: <code>airlines</code></p></div>', unsafe_allow_html=True)

tab_view, tab_add = st.tabs(["📋 View All", "➕ Add Airline"])

with tab_view:
    try:
        rows = execute_query("""
            SELECT a.airline_id, a.airline_code, a.airline_name, a.contact_no,
                   a.created_at,
                   COUNT(f.flight_no) AS total_flights
            FROM airlines a
            LEFT JOIN flights f ON a.airline_id=f.airline_id
            GROUP BY a.airline_id ORDER BY a.airline_code
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    heads = ["airline_id","airline_code","airline_name","contact_no","total_flights","created_at"]
    labels = ["ID","Code","Airline Name","Contact No","Flights","Created At"]
    th = "".join(f"<th>{l}</th>" for l in labels)
    trs = ""
    for r in rows:
        trs += f"""<tr>
          <td>{r["airline_id"]}</td>
          <td><b>{r["airline_code"]}</b></td>
          <td>{r["airline_name"]}</td>
          <td>{r["contact_no"] or "—"}</td>
          <td style='text-align:center'>{r["total_flights"]}</td>
          <td>{str(r["created_at"])[:10] if r["created_at"] else "—"}</td>
        </tr>"""
    st.markdown(f'<div class="table-wrap"><table class="db-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>', unsafe_allow_html=True)
    st.caption(f"{len(rows)} rows in airlines table")

with tab_add:
    with st.form("add_airline"):
        c1,c2 = st.columns(2)
        with c1:
            a_name  = st.text_input("Airline Name *", placeholder="IndiGo Airlines")
            a_code  = st.text_input("Airline Code *", placeholder="6E")
        with c2:
            a_phone = st.text_input("Contact No",    placeholder="1800-xxx-xxxx")
        b1,b2 = st.columns(2)
        with b2: sub = st.form_submit_button("➕ Insert Row", use_container_width=True)
        with b1: st.form_submit_button("Clear", use_container_width=True)

    if sub:
        if not a_name or not a_code:
            st.error("Name and Code are required.")
        else:
            try:
                execute_query("""
    INSERT INTO airlines (airline_name, airline_code, contact_no)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE
    contact_no = VALUES(contact_no)
""", (a_name, a_code.upper(), a_phone), fetch=False)
                st.success(f"✅ Airline {a_code.upper()} inserted."); st.rerun()
            except Exception as e: st.error(f"Error: {e}")
