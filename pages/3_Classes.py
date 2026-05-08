"""pages/3_Classes.py — Classes & Fares table"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query
from utils.helpers import fmt_currency

st.set_page_config(page_title="Classes · SkyWay", page_icon="💺", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>💺 Classes &amp; Fares</h1><p>Table: <code>classes</code></p></div>', unsafe_allow_html=True)

tab_view, tab_add, tab_edit = st.tabs(["📋 View All", "➕ Add Class", "✏️ Edit Fare"])

with tab_view:
    try:
        rows = execute_query("""
            SELECT c.class_id, c.flight_no, f.source, f.destination,
                   c.class_type, c.fare, c.total_seats,
                   COALESCE(
                     (SELECT COUNT(*) FROM tickets t WHERE t.class_id=c.class_id AND t.status='confirmed'),0
                   ) AS booked
            FROM classes c JOIN flights f ON c.flight_no=f.flight_no
            ORDER BY c.flight_no, FIELD(c.class_type,'Economy','Business','First')
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    heads = ["class_id","flight_no","route","class_type","fare","total_seats","booked","available"]
    labels = ["ID","Flight No","Route","Class","Fare","Total Seats","Booked","Available"]
    th = "".join(f"<th>{l}</th>" for l in labels)
    CPILL = {"Economy":"pill-blue","Business":"pill-green","First":"pill-yellow"}
    trs = ""
    for r in rows:
        avail = int(r["total_seats"]) - int(r["booked"])
        cpill = CPILL.get(r["class_type"],"pill-gray")
        avail_col = "#15803d" if avail > 5 else "#b91c1c"
        trs += f"""<tr>
          <td>{r["class_id"]}</td>
          <td><b>{r["flight_no"]}</b></td>
          <td>{r["source"]} → {r["destination"]}</td>
          <td><span class="pill {cpill}">{r["class_type"]}</span></td>
          <td><b>{fmt_currency(r["fare"])}</b></td>
          <td style='text-align:center'>{r["total_seats"]}</td>
          <td style='text-align:center'>{r["booked"]}</td>
          <td style='text-align:center;color:{avail_col};font-weight:700'>{avail}</td>
        </tr>"""
    st.markdown(f'<div class="table-wrap"><table class="db-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>', unsafe_allow_html=True)
    st.caption(f"{len(rows)} rows in classes table")

with tab_add:
    try:
        fl_list = execute_query(
            "SELECT flight_no, source, destination FROM flights ORDER BY flight_no"
        )
        fl_map = {
            f"{f['flight_no']} ({f['source']}→{f['destination']})": f["flight_no"]
            for f in fl_list
        }
    except Exception as e:
        st.error(f"DB error: {e}")
        st.stop()

    with st.form("add_class"):
        c1, c2, c3 = st.columns(3)

        with c1:
            fl_sel = st.selectbox("Flight *", list(fl_map))

        with c2:
            ctype = st.selectbox("Class Type *", ["Economy", "Business", "First"])

        with c3:
            fare = st.number_input("Fare (₹) *", min_value=1, value=3500, step=100)

        c4, _ = st.columns([1, 2])
        with c4:
            seats = st.number_input("Total Seats *", min_value=1, value=40)

        submit = st.form_submit_button("➕ Insert / Update", use_container_width=True)

        # ✅ INSIDE form → no Pylance error
        if submit:
            try:
                execute_query("""
                    INSERT INTO classes (class_type, fare, total_seats, flight_no)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        fare = VALUES(fare),
                        total_seats = VALUES(total_seats)
                """, (ctype, fare, seats, fl_map[fl_sel]), fetch=False)

                st.success("✅ Class added or updated successfully.")
                st.rerun()

            except Exception as e:
                st.error(f"Error: {e}")

with tab_edit:
    try:
        cls_list = execute_query("""
            SELECT c.class_id, c.flight_no, c.class_type, c.fare, c.total_seats
            FROM classes c ORDER BY c.flight_no, c.class_type
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    if not cls_list:
        st.info("No classes found."); st.stop()

    opts = {f"[{c['class_id']}] {c['flight_no']} — {c['class_type']}  {fmt_currency(c['fare'])}": c["class_id"] for c in cls_list}
    sel  = st.selectbox("Select Class Row", list(opts))
    cid  = opts[sel]
    crow = [c for c in cls_list if c["class_id"] == cid][0]

    with st.form("edit_class"):
        c1,c2 = st.columns(2)
        with c1: n_fare  = st.number_input("Fare (₹)", min_value=1, value=int(crow["fare"]), step=100)
        with c2: n_seats = st.number_input("Total Seats", min_value=1, value=int(crow["total_seats"]))
        bu1,bu2 = st.columns(2)
        with bu1: upd = st.form_submit_button("💾 Update", use_container_width=True)
        with bu2: del_ = st.form_submit_button("🗑️ Delete", use_container_width=True)

    if upd:
        try:
            execute_query("UPDATE classes SET fare=%s,total_seats=%s WHERE class_id=%s",
                          (n_fare, n_seats, cid), fetch=False)
            st.success("✅ Row updated."); st.rerun()
        except Exception as e: st.error(f"Error: {e}")
    if del_:
        try:
            execute_query("DELETE FROM classes WHERE class_id=%s", (cid,), fetch=False)
            st.success("✅ Row deleted."); st.rerun()
        except Exception as e: st.error(f"Error: {e}")
