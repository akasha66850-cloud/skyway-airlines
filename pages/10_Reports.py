"""pages/10_Reports.py — Reports & Stats: all shown as tables"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query
from utils.helpers import fmt_currency, fmt_datetime

st.set_page_config(page_title="Reports · SkyWay", page_icon="📊", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>📊 Reports &amp; Statistics</h1><p>Aggregated views across all database</p></div>', unsafe_allow_html=True)

tabs = st.tabs([
    "📈 Summary",
    "✈ Flight Load",
    "💰 Revenue",
    "🏆 Top Routes",
    "👥 Passenger Stats",
    "🔗 JOIN View",
])

# ══════════════════════════════════════════════════════════════
# TAB 1 — Summary
# ══════════════════════════════════════════════════════════════
with tabs[0]:
    st.markdown("#### Database Summary — Row Counts")
    try:
        tables = [
            ("flights",  "SELECT COUNT(*) AS n FROM flights"),
            ("airlines", "SELECT COUNT(*) AS n FROM airlines"),
            ("classes",  "SELECT COUNT(*) AS n FROM classes"),
            ("users",    "SELECT COUNT(*) AS n FROM users"),
            ("tickets",  "SELECT COUNT(*) AS n FROM tickets"),
            ("payments", "SELECT COUNT(*) AS n FROM payments"),
        ]
        counts = []
        for tbl, q in tables:
            r = execute_query(q)
            counts.append((tbl, r[0]["n"]))
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    trs = "".join(f"<tr><td><code>{t}</code></td><td style='text-align:center;font-weight:700;color:#1a6faf;font-size:1.1rem;'>{n}</td></tr>"
                  for t, n in counts)
    st.markdown(f"""
    <div class="table-wrap" style="max-width:380px;">
      <table class="db-table">
        <thead><tr><th>Table Name</th><th>Row Count</th></tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### Ticket Status Distribution")
    try:
        status_rows = execute_query("""
            SELECT status, COUNT(*) AS count,
                   ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM tickets),1) AS pct
            FROM tickets GROUP BY status ORDER BY count DESC
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    SPELL = {"confirmed":"pill-green","cancelled":"pill-red","pending":"pill-yellow"}
    trs2 = "".join(f"""<tr>
        <td><span class="pill {SPELL.get(r['status'],'pill-gray')}">{r['status']}</span></td>
        <td style='text-align:center;font-weight:700'>{r['count']}</td>
        <td style='text-align:center'>{r['pct']}%</td>
        <td><div style='height:14px;background:#1a6faf;border-radius:3px;width:{min(int(float(r["pct"])),100)}%;min-width:4px;'></div></td>
    </tr>""" for r in status_rows)

    st.markdown(f"""
    <div class="table-wrap" style="max-width:540px;">
      <table class="db-table">
        <thead><tr><th>Status</th><th>Count</th><th>%</th><th>Bar</th></tr></thead>
        <tbody>{trs2}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 2 — Flight Load
# ══════════════════════════════════════════════════════════════
with tabs[1]:
    st.markdown("#### Flight Seat Occupancy")
    try:
        rows = execute_query("""
            SELECT f.flight_no, a.airline_code,
                   f.source, f.destination, f.status,
                   f.total_seats,
                   COALESCE(SUM(CASE WHEN t.status='confirmed' THEN 1 ELSE 0 END),0) AS booked,
                   f.total_seats - COALESCE(SUM(CASE WHEN t.status='confirmed' THEN 1 ELSE 0 END),0) AS available
            FROM flights f
            JOIN airlines a ON f.airline_id = a.airline_id
            LEFT JOIN tickets t ON f.flight_no = t.flight_no
            GROUP BY f.flight_no, a.airline_code, f.source, f.destination,
                     f.status, f.total_seats
            ORDER BY booked DESC
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    SPELL2 = {"scheduled":"pill-blue","delayed":"pill-yellow","cancelled":"pill-red","completed":"pill-gray"}
    trs = ""
    for r in rows:
        tot = int(r["total_seats"] or 0)
        bkd = int(r["booked"] or 0)

        pct = round((bkd * 100 / tot), 1) if tot > 0 else 0
        bar_w = min(pct, 100)

        sp = SPELL2.get(str(r["status"]), "pill-gray")
        avail_c = "#15803d" if int(r["available"]) > 5 else "#b91c1c"
        trs += f"""<tr>
          <td><b>{r["flight_no"]}</b></td>
          <td>{r["airline_code"]}</td>
          <td>{r["source"]} → {r["destination"]}</td>
          <td><span class="pill {sp}">{r["status"]}</span></td>
          <td style='text-align:center'>{tot}</td>
          <td style='text-align:center;font-weight:700;color:#1a6faf'>{bkd}</td>
          <td style='text-align:center;font-weight:700;color:{avail_c}'>{r["available"]}</td>
          <td style='text-align:center'>{pct}%</td>
          <td style='min-width:100px;'><div style='height:12px;background:#dbeafe;border-radius:3px;overflow:hidden;'>
            <div style='height:100%;background:#1a6faf;width:{bar_w}%;'></div></div></td>
        </tr>"""

    st.markdown(f"""
    <div class="table-wrap">
      <table class="db-table">
        <thead><tr>
          <th>Flight</th><th>Airline</th><th>Route</th><th>Status</th>
          <th>Total</th><th>Booked</th><th>Available</th><th>Load %</th><th>Fill Bar</th>
        </tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 3 — Revenue
# ══════════════════════════════════════════════════════════════
with tabs[2]:
    st.markdown("#### Revenue by Airline")
    try:
        rows = execute_query("""
            SELECT a.airline_code, a.airline_name,
                   COUNT(p.transaction_id) AS transactions,
                   COALESCE(SUM(CASE WHEN p.status='success' THEN p.amount ELSE 0 END),0) AS revenue,
                   COALESCE(SUM(CASE WHEN p.status='refunded' THEN p.amount ELSE 0 END),0) AS refunded
            FROM airlines a
            LEFT JOIN flights  f ON a.airline_id = f.airline_id
            LEFT JOIN tickets  t ON f.flight_no  = t.flight_no
            LEFT JOIN payments p ON t.pnr_no     = p.pnr_no
            GROUP BY a.airline_id, a.airline_code, a.airline_name
            ORDER BY revenue DESC
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    trs = "".join(f"""<tr>
      <td><b>{r["airline_code"]}</b></td>
      <td>{r["airline_name"]}</td>
      <td style='text-align:center'>{r["transactions"]}</td>
      <td><b>{fmt_currency(r["revenue"])}</b></td>
      <td style='color:#b91c1c'>{fmt_currency(r["refunded"])}</td>
      <td><b>{fmt_currency(float(r["revenue"]) - float(r["refunded"]))}</b></td>
    </tr>""" for r in rows)

    st.markdown(f"""
    <div class="table-wrap">
      <table class="db-table">
        <thead><tr>
          <th>Code</th><th>Airline</th><th>Transactions</th>
          <th>Gross Revenue</th><th>Refunds</th><th>Net Revenue</th>
        </tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### Revenue by Payment Mode")
    try:
        rows2 = execute_query("""
            SELECT payment_mode,
                   COUNT(*) AS count,
                   SUM(CASE WHEN status='success' THEN amount ELSE 0 END) AS revenue
            FROM payments
            GROUP BY payment_mode ORDER BY revenue DESC
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    trs2 = "".join(f"""<tr>
      <td>{r["payment_mode"]}</td>
      <td style='text-align:center'>{r["count"]}</td>
      <td><b>{fmt_currency(r["revenue"])}</b></td>
    </tr>""" for r in rows2)

    st.markdown(f"""
    <div class="table-wrap" style="max-width:440px;">
      <table class="db-table">
        <thead><tr><th>Payment Mode</th><th>Transactions</th><th>Revenue</th></tr></thead>
        <tbody>{trs2}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 4 — Top Routes
# ══════════════════════════════════════════════════════════════
with tabs[3]:
    st.markdown("#### Top Routes by Bookings")
    try:
        rows = execute_query("""
            SELECT f.source, f.source_code, f.destination, f.destination_code,
                   COUNT(t.pnr_no) AS bookings,
                   COALESCE(SUM(CASE WHEN p.status='success' THEN p.amount ELSE 0 END),0) AS revenue,
                   ROUND(AVG(CASE WHEN p.status='success' THEN p.amount END),0) AS avg_fare
            FROM flights f
            LEFT JOIN tickets  t ON f.flight_no = t.flight_no AND t.status='confirmed'
            LEFT JOIN payments p ON t.pnr_no    = p.pnr_no
            GROUP BY f.source, f.source_code, f.destination, f.destination_code
            ORDER BY bookings DESC
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    max_bk = max((int(r["bookings"]) for r in rows), default=0)
if max_bk == 0:
    max_bk = 1
    trs = ""
    for i, r in enumerate(rows, 1):
        bk = int(r["bookings"])
        bar_w = round(bk * 100 / max_bk)
        trs += f"""<tr>
          <td style='text-align:center;font-weight:700;color:#1a6faf'>#{i}</td>
          <td><b>{r["source_code"]}</b> {r["source"]}</td>
          <td><b>{r["destination_code"]}</b> {r["destination"]}</td>
          <td style='text-align:center;font-weight:700'>{bk}</td>
          <td><div style='height:12px;background:#dbeafe;border-radius:3px;overflow:hidden;'>
            <div style='height:100%;background:#1a6faf;width:{bar_w}%;'></div></div></td>
          <td><b>{fmt_currency(r["revenue"])}</b></td>
          <td>{fmt_currency(r["avg_fare"] or 0)}</td>
        </tr>"""

    st.markdown(f"""
    <div class="table-wrap">
      <table class="db-table">
        <thead><tr>
          <th>Rank</th><th>Origin</th><th>Destination</th>
          <th>Bookings</th><th>Bar</th><th>Revenue</th><th>Avg Fare</th>
        </tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 5 — Passenger Stats
# ══════════════════════════════════════════════════════════════
with tabs[4]:
    st.markdown("#### Bookings by Class Type")
    try:
        rows = execute_query("""
            SELECT c.class_type,
                   COUNT(t.pnr_no) AS bookings,
                   COALESCE(SUM(CASE WHEN p.status='success' THEN p.amount ELSE 0 END),0) AS revenue
            FROM classes c
            LEFT JOIN tickets  t ON c.class_id = t.class_id AND t.status='confirmed'
            LEFT JOIN payments p ON t.pnr_no   = p.pnr_no
            GROUP BY c.class_type
            ORDER BY FIELD(c.class_type,'Economy','Business','First')
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    CPILL = {"Economy":"pill-blue","Business":"pill-green","First":"pill-yellow"}
    trs = "".join(f"""<tr>
      <td><span class="pill {CPILL.get(r['class_type'],'pill-gray')}">{r['class_type']}</span></td>
      <td style='text-align:center;font-weight:700'>{r['bookings']}</td>
      <td><b>{fmt_currency(r['revenue'])}</b></td>
    </tr>""" for r in rows)

    st.markdown(f"""
    <div class="table-wrap" style="max-width:380px;">
      <table class="db-table">
        <thead><tr><th>Class</th><th>Bookings</th><th>Revenue</th></tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### Gender Distribution of Passengers")
    try:
        rows2 = execute_query("""
            SELECT passenger_gender,
                   COUNT(*) AS count,
                   ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM tickets WHERE passenger_gender IS NOT NULL),1) AS pct
            FROM tickets
            WHERE passenger_gender IS NOT NULL AND status='confirmed'
            GROUP BY passenger_gender
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    trs2 = "".join(f"""<tr>
      <td>{r['passenger_gender']}</td>
      <td style='text-align:center;font-weight:700'>{r['count']}</td>
      <td style='text-align:center'>{r['pct']}%</td>
      <td><div style='height:12px;background:#dbeafe;border-radius:3px;overflow:hidden;'>
        <div style='height:100%;background:#1a6faf;width:{min(int(float(r["pct"])),100)}%;'></div></div></td>
    </tr>""" for r in rows2)

    st.markdown(f"""
    <div class="table-wrap" style="max-width:440px;">
      <table class="db-table">
        <thead><tr><th>Gender</th><th>Count</th><th>%</th><th>Bar</th></tr></thead>
        <tbody>{trs2}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# TAB 6 — JOIN View
# ══════════════════════════════════════════════════════════════
with tabs[5]:
    st.markdown("#### Full JOIN: tickets ⋈ users ⋈ flights ⋈ classes ⋈ payments")
    st.caption("Demonstrates a 5-table JOIN query across the entire schema.")

    

    try:
        rows = execute_query("""
    SELECT t.pnr_no,
           CONCAT(u.f_name, ' ', u.l_name) AS user_name,
           t.passenger_name, t.passenger_gender,
           f.flight_no, a.airline_code,
           f.source, f.destination, t.travel_date,
           c.class_type, c.fare,
           t.seat_no, t.status AS ticket_status,
           p.payment_mode, p.amount, p.status AS pay_status
    FROM tickets t
    JOIN users    u ON t.user_id    = u.user_id
    JOIN flights  f ON t.flight_no  = f.flight_no
    JOIN airlines a ON f.airline_id = a.airline_id
    JOIN classes  c ON t.class_id   = c.class_id
    LEFT JOIN payments p ON t.pnr_no = p.pnr_no
    ORDER BY t.pnr_no
    LIMIT 50
""")
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    if not rows:
        st.info("No joined data yet — book some tickets first.")
    else:
        TPILL = {"confirmed":"pill-green","cancelled":"pill-red","pending":"pill-yellow"}
        PPILL = {"success":"pill-green","failed":"pill-red","refunded":"pill-gray","pending":"pill-yellow"}
        labels = ["PNR","User","Passenger","Gender","Flight","Airline",
                  "From","To","Date","Class","Fare","Seat","Ticket","Mode","Amount","Payment"]
        th = "".join(f"<th>{l}</th>" for l in labels)
        trs = ""
        for r in rows:
            tp = TPILL.get(str(r["ticket_status"]),"pill-gray")
            pp = PPILL.get(str(r["pay_status"]),"pill-gray")
            trs += f"""<tr>
              <td><b>{r["pnr_no"]}</b></td>
              <td>{r["user_name"]}</td>
              <td>{r["passenger_name"]}</td>
              <td>{r["passenger_gender"] or "—"}</td>
              <td>{r["flight_no"]}</td>
              <td>{r["airline_code"]}</td>
              <td>{r["source"]}</td>
              <td>{r["destination"]}</td>
              <td>{str(r["travel_date"])}</td>
              <td>{r["class_type"]}</td>
              <td>{fmt_currency(r["fare"])}</td>
              <td>{r["seat_no"]}</td>
              <td><span class="pill {tp}">{r["ticket_status"]}</span></td>
              <td>{r["payment_mode"] or "—"}</td>
              <td>{fmt_currency(r["amount"] or 0)}</td>
              <td><span class="pill {pp}">{r["pay_status"] or "—"}</span></td>
            </tr>"""

        st.markdown(f"""
        <div class="table-wrap">
          <table class="db-table">
            <thead><tr>{th}</tr></thead>
            <tbody>{trs}</tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)
        st.caption(f"{len(rows)} rows returned from 5-table JOIN")
