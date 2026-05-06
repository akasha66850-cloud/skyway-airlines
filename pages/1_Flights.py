"""pages/1_Flights.py — Flights table (with Distance + Seat_Available from ER diagram)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
import datetime

st.set_page_config(page_title="Flights · SkyWay", page_icon="✈", layout="wide", initial_sidebar_state="expanded")

from styles  import inject_css
from sidebar import render_sidebar
from utils.db      import execute_query
from utils.helpers import fmt_datetime
inject_css()
render_sidebar()

st.markdown('<div class="page-title"><h1>✈ Flights</h1>'
            '<p>Table: <code>flights</code> — includes Distance &amp; Seat_Available (ER diagram fields)</p></div>',
            unsafe_allow_html=True)

tab_view, tab_add, tab_edit = st.tabs(["📋 View All", "➕ Add Flight", "✏️ Edit / Delete"])

# ── VIEW ───────────────────────────────────────────────────────
with tab_view:
    try:
        rows = execute_query("""
            SELECT f.flight_no, f.flight_name, a.airline_name, a.airline_code,
                   f.source, f.source_code, f.destination, f.destination_code,
                   f.dep_time, f.arr_time, f.duration, f.distance,
                   f.seat_available, f.total_seats, f.status
            FROM flights f
            JOIN airlines a ON f.airline_id = a.airline_id
            ORDER BY f.dep_time
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    PILL = {"scheduled":"pill-blue","delayed":"pill-yellow",
            "cancelled":"pill-red","completed":"pill-gray"}
    heads = ["Flight No","Name","Airline","Source","Code","Destination","Code",
             "Departure","Arrival","Duration","Distance(km)","Avail Seats","Total","Status"]
    th = "".join(f"<th>{h}</th>" for h in heads)
    trs = ""
    for r in rows:
        p = PILL.get(str(r["status"]),"pill-gray")
        avail = int(r["seat_available"] or 0)
        avail_col = "#15803d" if avail > 10 else "#b91c1c"
        trs += f"""<tr>
          <td><b>{r['flight_no']}</b></td>
          <td>{r['flight_name']}</td>
          <td>{r['airline_code']}</td>
          <td>{r['source']}</td><td>{r['source_code']}</td>
          <td>{r['destination']}</td><td>{r['destination_code']}</td>
          <td>{fmt_datetime(r['dep_time'])}</td>
          <td>{fmt_datetime(r['arr_time'])}</td>
          <td>{r['duration'] or '—'}</td>
          <td style='text-align:center'>{r['distance'] or '—'}</td>
          <td style='text-align:center;color:{avail_col};font-weight:700'>{avail}</td>
          <td style='text-align:center'>{r['total_seats']}</td>
          <td><span class="pill {p}">{r['status']}</span></td>
        </tr>"""
    st.markdown(f'<div class="table-wrap" style="overflow-x:auto"><table class="db-table">'
                f'<thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>',
                unsafe_allow_html=True)
    st.caption(f"{len(rows)} rows in flights table")

# ── ADD ────────────────────────────────────────────────────────
with tab_add:
    try:
        airlines = execute_query("SELECT airline_id, airline_name, airline_code FROM airlines ORDER BY airline_name")
        a_map = {f"{a['airline_code']} — {a['airline_name']}": a["airline_id"] for a in airlines}
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    with st.form("add_flight"):
        c1, c2 = st.columns(2)
        with c1:
            fno      = st.text_input("Flight No *",   placeholder="6E-999")
            fname    = st.text_input("Flight Name *", placeholder="IndiGo Express")
            al       = st.selectbox("Airline *",      list(a_map))
            seats    = st.number_input("Total Seats",  min_value=1, max_value=600, value=60)
            distance = st.number_input("Distance (km)", min_value=0, value=0)
        with c2:
            src  = st.text_input("Source City *",   placeholder="Mumbai")
            srcc = st.text_input("Source Code *",   placeholder="BOM")
            dst  = st.text_input("Destination *",   placeholder="Delhi")
            dstc = st.text_input("Dest Code *",     placeholder="DEL")
        c3, c4, c5 = st.columns(3)
        with c3:
            dd = st.date_input("Dep Date", value=datetime.date.today() + datetime.timedelta(days=1))
            dt = st.time_input("Dep Time", value=datetime.time(6, 0))
        with c4:
            ad = st.date_input("Arr Date", value=datetime.date.today() + datetime.timedelta(days=1))
            at = st.time_input("Arr Time", value=datetime.time(8, 30))
        with c5:
            dur    = st.text_input("Duration",        placeholder="2h 30m")
            status = st.selectbox("Status",           ["scheduled","delayed","cancelled","completed"])
        b1, b2 = st.columns(2)
        with b2: sub = st.form_submit_button("➕ Insert Row", use_container_width=True)
        with b1: st.form_submit_button("Clear", use_container_width=True)

    if sub:
        if not all([fno, fname, src, srcc, dst, dstc]):
            st.error("Fill all required (*) fields.")
        else:
            try:
                execute_query("""
                    INSERT INTO flights
                      (flight_no, flight_name, source, source_code, destination, destination_code,
                       dep_time, arr_time, duration, distance, seat_available, total_seats,
                       airline_id, status)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (fno, fname, src, srcc, dst, dstc,
                      f"{dd} {dt}", f"{ad} {at}", dur,
                      distance or None, seats, seats,
                      a_map[al], status), fetch=False)
                st.success(f"✅ Flight {fno} inserted."); st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

# ── EDIT / DELETE ──────────────────────────────────────────────
with tab_edit:
    try:
        fl_list = execute_query("SELECT flight_no, source, destination FROM flights ORDER BY flight_no")
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    if not fl_list:
        st.info("No flights."); st.stop()

    opts = {f"{f['flight_no']}  ({f['source']} → {f['destination']})": f["flight_no"] for f in fl_list}
    sel  = st.selectbox("Select Flight", list(opts))
    fno  = opts[sel]

    try:
        fl = execute_query("SELECT * FROM flights WHERE flight_no=%s", (fno,))[0]
    except Exception as e:
        st.error(f"Error: {e}"); st.stop()

    with st.form("edit_flight"):
        c1, c2, c3 = st.columns(3)
        with c1:
            n_name   = st.text_input("Flight Name",   value=fl.get("flight_name",""))
            n_src    = st.text_input("Source",        value=fl.get("source",""))
            n_dst    = st.text_input("Destination",   value=fl.get("destination",""))
        with c2:
            n_dur    = st.text_input("Duration",      value=fl.get("duration","") or "")
            n_dist   = st.number_input("Distance (km)", min_value=0,
                                       value=int(fl.get("distance") or 0))
            n_seats  = st.number_input("Total Seats", min_value=1,
                                       value=int(fl.get("total_seats", 60)))
        with c3:
            statuses = ["scheduled","delayed","cancelled","completed"]
            n_status = st.selectbox("Status", statuses,
                                    index=statuses.index(fl.get("status","scheduled")))
        bu1, bu2, _ = st.columns(3)
        with bu1: upd  = st.form_submit_button("💾 Update Row",  use_container_width=True)
        with bu2: del_ = st.form_submit_button("🗑️ Delete Row",  use_container_width=True)

    if upd:
        try:
            execute_query("""
                UPDATE flights
                SET flight_name=%s, source=%s, destination=%s,
                    duration=%s, distance=%s, total_seats=%s, status=%s
                WHERE flight_no=%s
            """, (n_name, n_src, n_dst, n_dur, n_dist or None,
                  n_seats, n_status, fno), fetch=False)
            st.success("✅ Row updated."); st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

    if del_:
        try:
            execute_query("DELETE FROM flights WHERE flight_no=%s", (fno,), fetch=False)
            st.success("✅ Row deleted."); st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")
