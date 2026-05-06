"""
pages/9_Reviews.py — Customer Reviews table
Adds a `reviews` table if it doesn't exist, seeds sample data,
lets users add new reviews and shows all as a table.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query

st.set_page_config(page_title="Reviews · SkyWay", page_icon="⭐", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>⭐ Customer Reviews</h1><p><code>reviews</code></p></div>', unsafe_allow_html=True)

# ── Auto-create reviews table if missing ───────────────────────
try:
    execute_query("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id    INT AUTO_INCREMENT PRIMARY KEY,
            passenger_name VARCHAR(100) NOT NULL,
            flight_no    VARCHAR(20),
            rating       TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
            comment      TEXT,
            review_date  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (flight_no) REFERENCES flights(flight_no) ON DELETE SET NULL
        )
    """, fetch=False)
except Exception as e:
    st.error(f"DB error creating reviews table: {e}"); st.stop()

# ── Seed sample reviews if table is empty ──────────────────────
try:
    count = execute_query("SELECT COUNT(*) AS n FROM reviews")[0]["n"]
    if count == 0:
        seed = [
            ("Priya Sharma",    "6E-201", 5, "Very smooth flight, excellent service!"),
            ("Rahul Mehta",     "AI-101", 4, "Good food, slight delay on departure."),
            ("Ananya Singh",    "SG-305", 5, "Best budget flight I've taken. On time!"),
            ("Vikram Nair",     "UK-802", 3, "Seat was uncomfortable but crew was polite."),
            ("Sneha Patel",     "6E-202", 4, "Clean aircraft, smooth landing."),
            ("Arjun Kumar",     "AI-101", 5, "Air India never disappoints. Loved the Maharaja meal."),
            ("Deepa Iyer",      "SG-110", 2, "Flight delayed by 2 hours. No communication from staff."),
            ("Karthik Rajan",   "UK-802", 5, "Vistara is premium for a reason. Worth every rupee."),
            ("Meena Gupta",     "6E-201", 4, "Quick boarding, left on time. Will fly again."),
            ("Suresh Babu",     "AI-202", 3, "Average experience. Nothing special."),
        ]
        for name, fno, rating, comment in seed:
            execute_query(
                "INSERT INTO reviews (passenger_name, flight_no, rating, comment) VALUES (%s,%s,%s,%s)",
                (name, fno, rating, comment), fetch=False)
except Exception:
    pass  # seed failure is non-critical

tab_view, tab_add = st.tabs(["📋 All Reviews", "✍️ Add Review"])

# ── VIEW ───────────────────────────────────────────────────────
with tab_view:
    with st.expander("🔍 Filter", expanded=False):
        fc1, fc2 = st.columns(2)
        with fc1: f_flight = st.text_input("Flight No", placeholder="e.g. 6E-201")
        with fc2: f_rating = st.selectbox("Min Rating", ["All", "5 ⭐", "4 ⭐", "3 ⭐", "2 ⭐", "1 ⭐"])

    q = """
        SELECT r.review_id, r.passenger_name, r.flight_no,
               COALESCE(CONCAT(f.source,' → ',f.destination), '—') AS route,
               r.rating, r.comment, r.review_date
        FROM reviews r
        LEFT JOIN flights f ON r.flight_no = f.flight_no
        WHERE 1=1
    """
    params = []
    if f_flight:
        q += " AND r.flight_no LIKE %s"; params.append(f"%{f_flight}%")
    if f_rating != "All":
        min_r = int(f_rating[0])
        q += " AND r.rating >= %s"; params.append(min_r)
    q += " ORDER BY r.review_date DESC"

    try:
        rows = execute_query(q, params)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    def stars(n):
        return "★" * int(n) + "☆" * (5 - int(n))

    def star_color(n):
        if n >= 5: return "#15803d"
        if n >= 4: return "#1a6faf"
        if n >= 3: return "#92400e"
        return "#b91c1c"

    if not rows:
        st.info("No reviews found.")
    else:
        trs = ""
        for r in rows:
            rt = int(r["rating"])
            sc = star_color(rt)
            trs += f"""<tr>
              <td>{r["review_id"]}</td>
              <td>{r["passenger_name"]}</td>
              <td>{r["flight_no"] or "—"}</td>
              <td>{r["route"]}</td>
              <td style='color:{sc};font-size:1rem;letter-spacing:1px;'>{stars(rt)}</td>
              <td style='text-align:center;font-weight:700;color:{sc};'>{rt}/5</td>
              <td style='max-width:320px;font-size:.82rem;'>{r["comment"] or "—"}</td>
              <td>{str(r["review_date"])[:10] if r["review_date"] else "—"}</td>
            </tr>"""

        st.markdown(f"""
        <div class="table-wrap">
          <table class="db-table">
            <thead><tr>
              <th>ID</th><th>Passenger</th><th>Flight</th><th>Route</th>
              <th>Stars</th><th>Rating</th><th>Comment</th><th>Date</th>
            </tr></thead>
            <tbody>{trs}</tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)
        st.caption(f"{len(rows)} review(s)")

        # Average rating summary
        avg = sum(int(r["rating"]) for r in rows) / len(rows)
        dist = {i: sum(1 for r in rows if int(r["rating"]) == i) for i in range(1, 6)}
        st.markdown("---")
        st.markdown("#### Rating Summary")
        mc1, mc2, mc3, mc4, mc5 = st.columns(5)
        for col, i in zip([mc1, mc2, mc3, mc4, mc5], range(1, 6)):
            col.metric(f"{'★'*i}", dist[i])
        st.metric("Average Rating", f"{avg:.2f} / 5.00")

# ── ADD ────────────────────────────────────────────────────────
with tab_add:
    try:
        fl_list = execute_query("SELECT flight_no, source, destination FROM flights ORDER BY flight_no")
        fl_opts = ["(No specific flight)"] + [f"{f['flight_no']}  {f['source']}→{f['destination']}" for f in fl_list]
        fl_map  = {f"{f['flight_no']}  {f['source']}→{f['destination']}": f["flight_no"] for f in fl_list}
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    with st.form("add_review"):
        c1, c2 = st.columns(2)
        with c1:
            r_name   = st.text_input("Your Name *", placeholder="Passenger Name")
            r_flight = st.selectbox("Flight", fl_opts)
        with c2:
            r_rating  = st.select_slider("Rating *", options=[1, 2, 3, 4, 5], value=5)
            r_comment = st.text_input("Comment", placeholder="Share your experience...")

        b1, b2 = st.columns(2)
        with b1: st.form_submit_button("Clear", use_container_width=True)
        with b2: sub = st.form_submit_button("✍️ Submit Review", use_container_width=True)

    if sub:
        if not r_name.strip():
            st.error("Name is required.")
        else:
            fno_val = fl_map.get(r_flight, None)
            try:
                execute_query(
                    "INSERT INTO reviews (passenger_name, flight_no, rating, comment) VALUES (%s,%s,%s,%s)",
                    (r_name.strip(), fno_val, r_rating, r_comment.strip() or None),
                    fetch=False)
                st.success("✅ Review submitted!"); st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")
