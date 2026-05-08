import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
import datetime, random, string

st.set_page_config(page_title="Book Tickets · SkyWay", page_icon="📋",
                   layout="wide", initial_sidebar_state="expanded")

from styles           import inject_css
from sidebar          import render_sidebar
from utils.db         import execute_query, execute_transaction
from utils.helpers    import fmt_currency, fmt_datetime
from utils.pdf_ticket import generate_ticket_pdf

inject_css()
render_sidebar()

st.markdown(
    '<div class="pt"><h1>📋 Book Tickets</h1>'
    '<p>INSERT into <code>tickets</code> + <code>payments</code></p></div>',
    unsafe_allow_html=True,
)

# ── Helpers ────────────────────────────────────────────────────
def gen_pnr() -> str:
    for _ in range(20):
        pnr = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if not execute_query("SELECT 1 FROM tickets WHERE pnr_no=%s", (pnr,)):
            return pnr
    raise RuntimeError("Could not generate unique PNR")


def gen_txn() -> str:
    return "TXN" + "".join(random.choices(string.digits + string.ascii_uppercase, k=12))


def fetch_for_pdf(pnr: str) -> dict:
    """
    Pull all columns needed by generate_ticket_pdf().
    FIX: uses CONCAT(f_name, l_name) instead of u.name,
         uses u.mobile_no instead of u.phone.
    """
    rows = execute_query("""
        SELECT
            t.pnr_no, t.passenger_name, t.passenger_age, t.passenger_gender,
            t.seat_no, t.travel_date, t.status,
            c.class_type, c.fare,
            f.flight_no, f.flight_name,
            f.source, f.source_code,
            f.destination, f.destination_code,
            f.dep_time, f.arr_time, f.duration,
            f.status                                        AS flight_status,
            a.airline_name, a.airline_code, a.contact_no,
            CONCAT(COALESCE(u.f_name,''), ' ',
                   COALESCE(u.l_name,''))                   AS user_name,
            u.email                                         AS user_email,
            COALESCE(u.mobile_no, '—')                      AS user_phone,
            p.transaction_id, p.payment_mode,
            p.amount,
            p.status                                        AS payment_status,
            p.payment_date
        FROM tickets t
        JOIN classes  c  ON c.class_id  = t.class_id
        JOIN flights  f  ON f.flight_no  = t.flight_no
        JOIN airlines a  ON a.airline_id = f.airline_id
        JOIN users    u  ON u.user_id    = t.user_id
        LEFT JOIN payments p ON p.pnr_no = t.pnr_no
        WHERE t.pnr_no = %s
        LIMIT 1
    """, (pnr,))
    return rows[0] if rows else {}


# ══════════════════════════════════════════════════════════════
# STEP 1 — SELECT FLIGHT & CLASS
# ══════════════════════════════════════════════════════════════
st.markdown("### Step 1 — Select Flight & Class")

try:
    flights = execute_query("""
        SELECT f.flight_no, f.source, f.destination, f.dep_time, a.airline_code
        FROM flights f
        JOIN airlines a ON f.airline_id = a.airline_id
        WHERE f.status = 'scheduled'
        ORDER BY f.dep_time
    """)
except Exception as e:
    st.error(f"DB error: {e}"); st.stop()

if not flights:
    st.warning("No scheduled flights available."); st.stop()

fl_map = {
    f"{f['flight_no']}  {f['airline_code']}  "
    f"{f['source']} → {f['destination']}  "
    f"({fmt_datetime(f['dep_time'])})": f["flight_no"]
    for f in flights
}

c1, c2, c3 = st.columns(3)
with c1:
    fl_sel = st.selectbox("Flight *", list(fl_map))
    fno    = fl_map[fl_sel]

try:
    classes = execute_query(
        "SELECT * FROM classes WHERE flight_no=%s ORDER BY fare", (fno,)
    )
except Exception as e:
    st.error(f"DB error: {e}"); st.stop()

cls_map = {f"{c['class_type']} — {fmt_currency(c['fare'])}": c for c in classes}

with c2:
    if not cls_map:
        st.error("No classes available for selected flight.")
        st.stop()

    cls_sel = st.selectbox("Class *", list(cls_map.keys()), index=0)

    if cls_sel is None:
        st.warning("Please select a class.")
        st.stop()

    cls_obj = cls_map.get(cls_sel)

    if cls_obj is None:
        st.error("Invalid class selection.")
        st.stop()

with c3:
    today       = datetime.date.today()
    travel_date = st.date_input(
        "Travel Date *",
        value=today + datetime.timedelta(days=1),
        min_value=today,
        max_value=today + datetime.timedelta(days=365),
    )

# Booked seats for this flight/class/date
try:
    booked_seats = {
        r["seat_no"] for r in execute_query("""
            SELECT seat_no FROM tickets
            WHERE flight_no=%s AND class_id=%s
              AND travel_date=%s AND status='confirmed'
        """, (fno, cls_obj["class_id"], str(travel_date)))
    }
except Exception:
    booked_seats = set()

total_seats  = int(cls_obj["total_seats"])
letters      = list("ABCDEF")
all_seats    = [
    f"{letters[c]}{r}"
    for r in range(1, (total_seats // 6) + 2)
    for c in range(6)
    if (r - 1) * 6 + c < total_seats
]
avail_seats  = [s for s in all_seats if s not in booked_seats]

# Availability summary
st.markdown(f"""
<div class="tw">
  <table class="db-table">
    <thead><tr>
      <th>Flight</th><th>Class</th><th>Fare</th>
      <th>Total Seats</th><th>Booked</th><th>Available</th>
    </tr></thead>
    <tbody><tr>
      <td><b>{fno}</b></td>
      <td>{cls_obj['class_type']}</td>
      <td><b>{fmt_currency(cls_obj['fare'])}</b></td>
      <td style="text-align:center">{total_seats}</td>
      <td style="text-align:center;color:#b91c1c;font-weight:700">{len(booked_seats)}</td>
      <td style="text-align:center;color:#15803d;font-weight:700">{len(avail_seats)}</td>
    </tr></tbody>
  </table>
</div>
""", unsafe_allow_html=True)

if not avail_seats:
    st.error("No available seats for this flight / class / date."); st.stop()

st.markdown("---")

# ══════════════════════════════════════════════════════════════
# STEP 2 — PASSENGER DETAILS  (no User ID field)
# ══════════════════════════════════════════════════════════════
st.markdown("### Step 2 — Enter Passenger Details")
st.info("💡 You can book multiple passengers at once.")

if "num_passengers" not in st.session_state:
    st.session_state.num_passengers = 1

col_add, col_rem, _ = st.columns([1, 1, 4])
with col_add:
    if st.button("➕ Add Passenger", use_container_width=True):
        if st.session_state.num_passengers < len(avail_seats):
            st.session_state.num_passengers += 1
        else:
            st.warning("Cannot exceed available seats.")
        st.rerun()
with col_rem:
    if st.button("➖ Remove Last", use_container_width=True):
        if st.session_state.num_passengers > 1:
            st.session_state.num_passengers -= 1
        st.rerun()

n = st.session_state.num_passengers
st.markdown('<div class="sh">PASSENGER ENTRY FORM</div>', unsafe_allow_html=True)

# Determine which user is logged in (session state) or default to user_id=1
session_user_id = st.session_state.get("user_id", 1)

passengers = []
with st.form("multi_book_form"):
    for i in range(n):
        st.markdown(
            f"<p style='font-size:.8rem;font-weight:700;color:#1a6faf;"
            f"margin:.7rem 0 .2rem'>Passenger {i + 1}</p>",
            unsafe_allow_html=True,
        )
        # 4 columns: Name | Age (with +/- buttons) | Gender | Seat
        pc1, pc2, pc3, pc4 = st.columns([3, 1, 2, 2])
        with pc1:
            pname = st.text_input("Full Name *", key=f"pname_{i}",
                                  placeholder="Passenger full name")
        with pc2:
            page = st.number_input(
                "Age", key=f"page_{i}",
                min_value=1, max_value=120, value=25, step=1,
            )
        with pc3:
            pgend = st.selectbox("Gender", ["Male", "Female", "Other"],
                                 key=f"pgend_{i}")
        with pc4:
            # Show only seats not already picked by earlier passengers in this form
            picked_so_far = [passengers[j]["seat"] for j in range(i)]
            remaining     = [s for s in avail_seats if s not in picked_so_far]
            pseat         = st.selectbox("Seat *", remaining, key=f"pseat_{i}")

        passengers.append({
            "name":    pname,
            "age":     page,
            "gender":  pgend,
            "seat":    pseat,
            "user_id": session_user_id,   # taken from session, not typed
        })

    pay_mode = st.radio(
        "Payment Mode",
        ["Credit Card", "Debit Card", "Net Banking", "UPI", "Wallet"],
        horizontal=True,
    )

    b1, b2 = st.columns(2)
    with b1: st.form_submit_button("Clear", use_container_width=True)
    with b2:
        sub = st.form_submit_button(
            f"✅ Book {n} Ticket(s) — {fmt_currency(cls_obj['fare'] * n)}",
            use_container_width=True,
        )

# ══════════════════════════════════════════════════════════════
# BOOKING LOGIC
# ══════════════════════════════════════════════════════════════
if sub:
    errors = []
    names  = [p["name"].strip() for p in passengers]
    seats  = [p["seat"] for p in passengers]

    if any(not nm for nm in names):
        errors.append("All passenger names are required.")
    if len(set(seats)) < len(seats):
        errors.append("Duplicate seat selections.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        booked_now, failed = [], []

        for p in passengers:
            # Race-condition guard
            conflict = execute_query("""
                SELECT 1 FROM tickets
                WHERE flight_no=%s AND class_id=%s
                  AND seat_no=%s AND travel_date=%s AND status='confirmed'
            """, (fno, cls_obj["class_id"], p["seat"], str(travel_date)))

            if conflict:
                failed.append(f"Seat {p['seat']} was just taken. Please pick another.")
                continue

            pnr    = gen_pnr()
            txn    = gen_txn()
            pay_ok = random.random() > 0.05   # 95% success simulation

            try:
                execute_transaction([
                    ("""INSERT INTO tickets
                            (pnr_no, user_id, flight_no, class_id, seat_no,
                             passenger_name, passenger_age, passenger_gender,
                             travel_date, status)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'confirmed')""",
                     (pnr, p["user_id"], fno, cls_obj["class_id"], p["seat"],
                      p["name"].strip(), int(p["age"]), p["gender"], str(travel_date))),

                    ("""INSERT INTO payments
                            (transaction_id, pnr_no, payment_mode, amount, status)
                        VALUES (%s,%s,%s,%s,%s)""",
                     (txn, pnr, pay_mode, float(cls_obj["fare"]),
                      "success" if pay_ok else "failed")),
                ])
                booked_now.append({
                    "pnr":    pnr,
                    "name":   p["name"].strip(),
                    "seat":   p["seat"],
                    "txn":    txn,
                    "pay_ok": pay_ok,
                })
            except Exception as ex:
                failed.append(f"Seat {p['seat']}: {ex}")

        # ── Success results ────────────────────────────────────
        if booked_now:
            st.success(f"🎉 {len(booked_now)} ticket(s) booked successfully!")

            rows_html = "".join(
                f"<tr>"
                f"<td><b>{b['pnr']}</b></td>"
                f"<td>{b['name']}</td>"
                f"<td>{b['seat']}</td>"
                f"<td style='font-size:.76rem'>{b['txn']}</td>"
                f"<td>{'✅ Success' if b['pay_ok'] else '❌ Failed'}</td>"
                f"</tr>"
                for b in booked_now
            )
            st.markdown(
                f'<div class="tw"><table class="db-table">'
                f'<thead><tr><th>PNR</th><th>Passenger</th><th>Seat</th>'
                f'<th>Transaction ID</th><th>Payment</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table></div>',
                unsafe_allow_html=True,
            )

            # ── PDF download section ───────────────────────────
            st.markdown("---")
            st.markdown("### 📄 Download Ticket PDF")
            st.info("Click below to download the boarding pass PDF for each ticket.")

            for b in booked_now:
                if not b["pay_ok"]:
                    st.warning(f"⚠️ No PDF for {b['pnr']} — payment failed.")
                    continue

                try:
                    td = fetch_for_pdf(b["pnr"])
                    if not td:
                        st.error(f"Could not fetch ticket data for {b['pnr']}."); continue

                    pdf_bytes = generate_ticket_pdf(td)

                    # Download card
                    st.markdown(f"""
                    <div style="background:#f0f7ff;border:1.5px solid #b3d4ef;
                         border-radius:10px;padding:14px 18px;margin-bottom:8px;">
                      <div style="font-weight:700;color:#0d4f82;font-size:.95rem;">
                        🎫 Ticket: {b['pnr']}
                      </div>
                      <div style="color:#5a7fa8;font-size:.82rem;margin-top:3px;">
                        {b['name']} &nbsp;·&nbsp; Seat {b['seat']} &nbsp;·&nbsp;
                        {fno} &nbsp;·&nbsp; {cls_obj['class_type']} &nbsp;·&nbsp;
                        {fmt_currency(cls_obj['fare'])}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                    st.download_button(
                        label=f"⬇️  Download PDF — {b['pnr']}",
                        data=pdf_bytes,
                        file_name=f"SkyWay_Ticket_{b['pnr']}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{b['pnr']}",
                        use_container_width=True,
                    )

                except Exception as ex:
                    st.error(f"PDF generation failed for {b['pnr']}: {ex}")

            st.session_state.num_passengers = 1

        for f_msg in failed:
            st.error(f_msg)
