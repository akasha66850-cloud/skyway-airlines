"""
pages/8_Cancel_Ticket.py — Cancel ticket by PNR

BUG FIX: The original code used a Search button + Confirm Cancel button.
When Confirm Cancel was clicked, Streamlit re-ran the page, the search
button state became False, and the ticket details disappeared before the
success message could show.

FIX: Store the searched PNR in st.session_state so it persists across
reruns. The cancel action updates the DB, stores a success message in
session_state, then reruns — the success message is displayed on the
fresh render, and the ticket is re-fetched to show the updated status.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db      import execute_query
from utils.helpers import fmt_datetime, fmt_currency

st.set_page_config(page_title="Cancel Ticket · SkyWay", page_icon="❌",
                   layout="wide", initial_sidebar_state="expanded")

from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()

st.markdown('<div class="page-title"><h1>❌ Cancel Ticket</h1>'
            '<p>UPDATE <code>tickets.status</code> → cancelled &amp; '
            '<code>payments.status</code> → refunded</p></div>',
            unsafe_allow_html=True)


# ── Helper: fetch ticket row ───────────────────────────────────
def fetch_ticket(pnr: str):
    """Return the ticket row dict or None."""
    try:
        rows = execute_query("""
            SELECT t.pnr_no, t.passenger_name, t.passenger_age, t.passenger_gender,
                   t.flight_no, t.seat_no, t.travel_date, t.date_time AS booked_at,
                   t.status AS ticket_status,
                   f.source, f.destination, f.dep_time, f.arr_time,
                   a.airline_name, a.airline_code,
                   c.class_type, c.fare,
                   p.transaction_id, p.payment_mode,
                   p.amount, p.status AS pay_status
            FROM tickets t
            JOIN flights  f ON t.flight_no  = f.flight_no
            JOIN airlines a ON f.airline_id  = a.airline_id
            JOIN classes  c ON t.class_id    = c.class_id
            LEFT JOIN payments p ON t.pnr_no = p.pnr_no
            WHERE t.pnr_no = %s
        """, (pnr,))
        return rows[0] if rows else None
    except Exception as e:
        st.error(f"DB error: {e}")
        return None


# ── Session state init ─────────────────────────────────────────
if "cancel_pnr"     not in st.session_state: st.session_state.cancel_pnr     = ""
if "cancel_msg"     not in st.session_state: st.session_state.cancel_msg     = ""
if "cancel_msg_type"not in st.session_state: st.session_state.cancel_msg_type= ""

# ── Show persisted success / error message ─────────────────────
if st.session_state.cancel_msg:
    if st.session_state.cancel_msg_type == "success":
        st.success(st.session_state.cancel_msg)
    else:
        st.error(st.session_state.cancel_msg)
    # Clear after showing once
    st.session_state.cancel_msg      = ""
    st.session_state.cancel_msg_type = ""

# ── Search bar ─────────────────────────────────────────────────
st.markdown("### Search Ticket by PNR")
col1, col2, col3, _ = st.columns([2, 1, 1, 2])
with col1:
    pnr_input = st.text_input(
        "PNR Number",
        value=st.session_state.cancel_pnr,
        placeholder="e.g. AB12CD34",
        label_visibility="collapsed",
        key="pnr_input_field"
    )
with col2:
    search_btn = st.button("🔍 Search", use_container_width=True)
with col3:
    if st.button("🔄 Clear", use_container_width=True):
        st.session_state.cancel_pnr = ""
        st.rerun()

# Update stored PNR when user clicks Search
if search_btn and pnr_input.strip():
    st.session_state.cancel_pnr = pnr_input.strip().upper()
    st.rerun()

# ── Display ticket if a PNR is stored ─────────────────────────
if st.session_state.cancel_pnr:
    pnr = st.session_state.cancel_pnr
    r   = fetch_ticket(pnr)

    if r is None:
        st.error(f"No ticket found with PNR **{pnr}**.")
    else:
        ts = r["ticket_status"]
        ps = r["pay_status"] or "pending"

        T_PILL = {"confirmed":"pill-green","cancelled":"pill-red","pending":"pill-yellow"}
        P_PILL = {"success":"pill-green","failed":"pill-red",
                  "refunded":"pill-gray","pending":"pill-yellow"}

        # ── Ticket details ─────────────────────────────────────
        st.markdown("#### Ticket Details")
        st.markdown(f"""
        <div class="table-wrap">
          <table class="db-table">
            <thead><tr>
              <th>PNR</th><th>Passenger</th><th>Age</th><th>Gender</th>
              <th>Flight</th><th>Airline</th><th>Route</th>
              <th>Class</th><th>Seat</th><th>Travel Date</th>
              <th>Dep Time</th><th>Fare</th><th>Status</th>
            </tr></thead>
            <tbody><tr>
              <td><b>{r['pnr_no']}</b></td>
              <td>{r['passenger_name']}</td>
              <td style='text-align:center'>{r['passenger_age'] or '—'}</td>
              <td>{r['passenger_gender'] or '—'}</td>
              <td>{r['flight_no']}</td>
              <td>{r['airline_code']}</td>
              <td>{r['source']} → {r['destination']}</td>
              <td>{r['class_type']}</td>
              <td>{r['seat_no']}</td>
              <td>{str(r['travel_date'])}</td>
              <td>{fmt_datetime(r['dep_time'])}</td>
              <td><b>{fmt_currency(r['fare'])}</b></td>
              <td><span class="pill {T_PILL.get(ts,'pill-gray')}">{ts}</span></td>
            </tr></tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)

        # ── Payment record ─────────────────────────────────────
        st.markdown("#### Payment Record")
        st.markdown(f"""
        <div class="table-wrap">
          <table class="db-table">
            <thead><tr>
              <th>Transaction ID</th><th>PNR</th><th>Mode</th>
              <th>Amount</th><th>Payment Status</th>
            </tr></thead>
            <tbody><tr>
              <td style='font-size:.78rem'>{r['transaction_id'] or '—'}</td>
              <td>{r['pnr_no']}</td>
              <td>{r['payment_mode'] or '—'}</td>
              <td><b>{fmt_currency(r['amount'] or 0)}</b></td>
              <td><span class="pill {P_PILL.get(ps,'pill-gray')}">{ps}</span></td>
            </tr></tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)

        # ── Cancel action ──────────────────────────────────────
        if ts == "cancelled":
            st.info("ℹ️ This ticket is already cancelled.")
        else:
            st.warning(
                f"⚠️ Cancelling PNR **{pnr}** will:\n"
                f"- Set `tickets.status` → **cancelled**\n"
                f"- Set `payments.status` → **refunded**\n"
                f"- Restore the seat on flight **{r['flight_no']}** (trigger)"
            )

            ca1, ca2, _ = st.columns([1, 1, 4])
            with ca1:
                confirm_cancel = st.button(
                    "❌ Confirm Cancel",
                    use_container_width=True,
                    type="primary",
                    key=f"confirm_cancel_{pnr}"
                )
            with ca2:
                if st.button("← Back / New Search", use_container_width=True,
                             key="back_search"):
                    st.session_state.cancel_pnr = ""
                    st.rerun()

            # ── THE FIX: store result in session_state BEFORE rerun ──
            if confirm_cancel:
                try:
                    execute_query(
                        "UPDATE tickets SET status='cancelled' WHERE pnr_no=%s",
                        (pnr,), fetch=False
                    )
                    execute_query(
                        "UPDATE payments SET status='refunded' WHERE pnr_no=%s",
                        (pnr,), fetch=False
                    )
                    # Store success message — will display on next render
                    st.session_state.cancel_msg      = (
                        f"✅ Ticket {pnr} cancelled successfully. "
                        f"Refund of {fmt_currency(r['amount'] or 0)} initiated."
                    )
                    st.session_state.cancel_msg_type = "success"
                    # Keep PNR so user sees updated status after rerun
                    st.rerun()

                except Exception as e:
                    st.session_state.cancel_msg      = f"Cancel failed: {e}"
                    st.session_state.cancel_msg_type = "error"
                    st.rerun()

st.markdown("---")

# ── All confirmed tickets table ────────────────────────────────
st.markdown("### All Confirmed Tickets")
st.caption("Click PNR → paste into search box above to cancel.")

try:
    all_tix = execute_query("""
        SELECT t.pnr_no, t.passenger_name, t.flight_no,
               f.source, f.destination, f.dep_time,
               t.travel_date, c.class_type, t.seat_no, c.fare,
               a.airline_code
        FROM tickets t
        JOIN flights  f ON t.flight_no = f.flight_no
        JOIN classes  c ON t.class_id  = c.class_id
        JOIN airlines a ON f.airline_id= a.airline_id
        WHERE t.status = 'confirmed'
        ORDER BY t.travel_date ASC
    """)
except Exception as e:
    st.error(f"DB error: {e}"); st.stop()

if not all_tix:
    st.info("No confirmed tickets found.")
else:
    trs = ""
    for r in all_tix:
        trs += f"""<tr>
          <td><b>{r['pnr_no']}</b></td>
          <td>{r['passenger_name']}</td>
          <td>{r['flight_no']}</td>
          <td>{r['airline_code']}</td>
          <td>{r['source']} → {r['destination']}</td>
          <td>{fmt_datetime(r['dep_time'])}</td>
          <td>{str(r['travel_date'])}</td>
          <td>{r['class_type']}</td>
          <td>{r['seat_no']}</td>
          <td><b>{fmt_currency(r['fare'])}</b></td>
        </tr>"""
    st.markdown(f"""
    <div class="table-wrap">
      <table class="db-table">
        <thead><tr>
          <th>PNR</th><th>Passenger</th><th>Flight</th><th>Airline</th>
          <th>Route</th><th>Dep Time</th><th>Travel Date</th>
          <th>Class</th><th>Seat</th><th>Fare</th>
        </tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    """, unsafe_allow_html=True)
    st.caption(f"{len(all_tix)} confirmed ticket(s)")
