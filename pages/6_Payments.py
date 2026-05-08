"""pages/6_Payments.py — Payments table"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db import execute_query
from utils.helpers import fmt_datetime, fmt_currency

st.set_page_config(page_title="Payments · SkyWay", page_icon="💳", layout="wide", initial_sidebar_state="expanded")
from styles  import inject_css
from sidebar import render_sidebar
inject_css()
render_sidebar()



st.markdown('<div class="page-title"><h1>💳 Payments</h1><p>Table: <code>payments</code></p></div>', unsafe_allow_html=True)

with st.expander("🔍 Filter", expanded=False):
    fc1,fc2 = st.columns(2)
    with fc1: f_pnr    = st.text_input("PNR No", placeholder="e.g. ABC12345")
    with fc2: f_status = st.selectbox("Payment Status", ["All","success","failed","pending","refunded"])

q = """
    SELECT p.transaction_id, p.pnr_no,
           t.flight_no, t.passenger_name,
           p.payment_mode, p.amount, p.status, p.payment_date
    FROM payments p
    JOIN tickets t ON p.pnr_no = t.pnr_no
    WHERE 1=1
"""
params = []
if f_pnr:              q += " AND p.pnr_no LIKE %s";  params.append(f"%{f_pnr}%")
if f_status != "All":  q += " AND p.status = %s";     params.append(f_status)
q += " ORDER BY p.payment_date DESC"

try:
    rows = execute_query(q, params)
except Exception as e:
    st.error(f"DB error: {e}"); st.stop()

PPILL = {"success":"pill-green","failed":"pill-red","pending":"pill-yellow","refunded":"pill-gray"}
labels = ["Transaction ID","PNR","Flight","Passenger","Mode","Amount","Status","Date"]
th = "".join(f"<th>{l}</th>" for l in labels)
trs = ""
total_success = 0
for r in rows:
    pp = PPILL.get(str(r["status"]),"pill-gray")
    amt = float(r["amount"] or 0)
    if r["status"] == "success": total_success += amt
    trs += f"""<tr>
      <td style='font-size:.78rem'>{r["transaction_id"]}</td>
      <td><b>{r["pnr_no"]}</b></td>
      <td>{r["flight_no"]}</td>
      <td>{r["passenger_name"]}</td>
      <td>{r["payment_mode"]}</td>
      <td><b>{fmt_currency(amt)}</b></td>
      <td><span class="pill {pp}">{r["status"]}</span></td>
      <td>{fmt_datetime(r["payment_date"])}</td>
    </tr>"""

st.markdown(f'<div class="table-wrap"><table class="db-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>', unsafe_allow_html=True)

# summary row
c1,c2,c3 = st.columns(3)
c1.metric("Total Transactions", len(rows))
success_count = sum(1 for r in rows if r["status"]=="success")
c2.metric("Successful Payments", success_count)
c3.metric("Total Revenue (Success)", fmt_currency(total_success))

# Admin: update payment status
st.markdown("---")
st.markdown("**Update Payment Status**")
with st.form("upd_payment"):
    p1,p2,p3 = st.columns(3)
    with p1: upd_txn    = st.text_input("Transaction ID")
    with p2: upd_status = st.selectbox("New Status", ["success","failed","pending","refunded"])
    with p3: st.markdown("<div style='height:27px'></div>",unsafe_allow_html=True)
    b1,b2 = st.columns([1,3])
    with b1: upd_sub = st.form_submit_button("💾 Update", use_container_width=True)

if upd_sub and upd_txn:
    try:
        execute_query("UPDATE payments SET status=%s WHERE transaction_id=%s",
                      (upd_status, upd_txn), fetch=False)
        st.success(f"✅ Payment {upd_txn} → {upd_status}"); st.rerun()
    except Exception as e: st.error(f"Error: {e}")
