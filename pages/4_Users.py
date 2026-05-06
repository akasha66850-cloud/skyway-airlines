"""pages/4_Users.py — Users table (aligned with ER diagram)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
import bcrypt

st.set_page_config(page_title="Users · SkyWay", page_icon="👥", layout="wide", initial_sidebar_state="expanded")

from styles  import inject_css
from sidebar import render_sidebar
from utils.db import execute_query
inject_css()
render_sidebar()

st.markdown('<div class="page-title"><h1>👥 Users</h1>'
            '<p>Table: <code>users</code> — aligned with ER diagram (F_Name, L_Name, DOB, Age, Gender, Mobile_No, Address, City, State, Pin_Code)</p></div>',
            unsafe_allow_html=True)

tab_view, tab_add, tab_edit = st.tabs(["📋 View All", "➕ Add User", "✏️ Edit User"])

# ── VIEW ───────────────────────────────────────────────────────
with tab_view:
    try:
        rows = execute_query("""
            SELECT u.user_id, u.username, u.f_name, u.l_name, u.dob,
                   u.age, u.gender, u.mobile_no, u.city, u.state,
                   u.email, u.role,
                   COUNT(t.pnr_no) AS total_bookings,
                   u.created_at
            FROM users u
            LEFT JOIN tickets t ON u.user_id = t.user_id
            GROUP BY u.user_id
            ORDER BY u.user_id
        """)
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    heads = ["ID","Username","First Name","Last Name","DOB","Age","Gender",
             "Mobile","City","State","Email","Role","Bookings","Joined"]
    th = "".join(f"<th>{h}</th>" for h in heads)
    trs = ""
    for r in rows:
        rp = "pill-yellow" if r["role"] == "admin" else "pill-blue"
        trs += f"""<tr>
          <td>{r['user_id']}</td>
          <td><b>{r['username']}</b></td>
          <td>{r['f_name'] or '—'}</td>
          <td>{r['l_name'] or '—'}</td>
          <td>{str(r['dob'])[:10] if r['dob'] else '—'}</td>
          <td style='text-align:center'>{r['age'] or '—'}</td>
          <td>{r['gender'] or '—'}</td>
          <td>{r['mobile_no'] or '—'}</td>
          <td>{r['city'] or '—'}</td>
          <td>{r['state'] or '—'}</td>
          <td>{r['email']}</td>
          <td><span class="pill {rp}">{r['role']}</span></td>
          <td style='text-align:center'>{r['total_bookings']}</td>
          <td>{str(r['created_at'])[:10] if r['created_at'] else '—'}</td>
        </tr>"""
    st.markdown(f'<div class="table-wrap" style="overflow-x:auto"><table class="db-table">'
                f'<thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>',
                unsafe_allow_html=True)
    st.caption(f"{len(rows)} rows in users table  ·  passwords hidden for security")

# ── ADD USER ───────────────────────────────────────────────────
with tab_add:
    st.markdown("#### Add New User (all ER diagram fields)")
    with st.form("add_user"):
        st.markdown("**Identity**")
        c1, c2, c3 = st.columns(3)
        with c1:
            u_username = st.text_input("Username *",    placeholder="arjun_k")
            u_fname    = st.text_input("First Name *",  placeholder="Arjun")
            u_lname    = st.text_input("Last Name *",   placeholder="Kumar")
        with c2:
            u_dob      = st.date_input("Date of Birth", value=None)
            u_age      = st.number_input("Age",         min_value=0, max_value=120, value=25)
            u_gender   = st.selectbox("Gender",         ["Male","Female","Other","—"])
        with c3:
            u_mobile   = st.text_input("Mobile No",     placeholder="9876543210")
            u_email    = st.text_input("Email *",       placeholder="arjun@email.com")
            u_role     = st.selectbox("Role",           ["user","admin"])

        st.markdown("**Address (3NF — split into atomic columns)**")
        a1, a2, a3, a4 = st.columns(4)
        with a1: u_address  = st.text_input("Street Address", placeholder="42 MG Road")
        with a2: u_city     = st.text_input("City",           placeholder="Mumbai")
        with a3: u_state    = st.text_input("State",          placeholder="Maharashtra")
        with a4: u_pin      = st.text_input("Pin Code",       placeholder="400001")

        st.markdown("**Password**")
        p1, p2 = st.columns(2)
        with p1: u_pass  = st.text_input("Password *",        type="password")
        with p2: u_pass2 = st.text_input("Confirm Password *",type="password")

        b1, b2 = st.columns(2)
        with b2: sub = st.form_submit_button("➕ Insert Row", use_container_width=True)
        with b1: st.form_submit_button("Clear", use_container_width=True)

    if sub:
        errors = []
        if not u_username.strip(): errors.append("Username required.")
        if not u_fname.strip():    errors.append("First name required.")
        if not u_lname.strip():    errors.append("Last name required.")
        if not u_email.strip():    errors.append("Email required.")
        if not u_pass:             errors.append("Password required.")
        if u_pass != u_pass2:      errors.append("Passwords do not match.")
        if len(u_pass) < 6:        errors.append("Password must be ≥ 6 characters.")

        if errors:
            for e in errors: st.error(e)
        else:
            try:
                hashed = bcrypt.hashpw(u_pass.encode(), bcrypt.gensalt()).decode()
                gender_val = None if u_gender == "—" else u_gender
                dob_val    = str(u_dob) if u_dob else None
                execute_query("""
                    INSERT INTO users
                      (username, f_name, l_name, dob, age, gender, mobile_no,
                       address, city, state, pin_code, email, password, role)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (u_username.strip(), u_fname.strip(), u_lname.strip(),
                      dob_val, u_age, gender_val, u_mobile.strip() or None,
                      u_address.strip() or None, u_city.strip() or None,
                      u_state.strip() or None, u_pin.strip() or None,
                      u_email.strip(), hashed, u_role), fetch=False)
                st.success(f"✅ User '{u_username.strip()}' inserted."); st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

# ── EDIT USER ──────────────────────────────────────────────────
with tab_edit:
    try:
        ulist = execute_query("SELECT user_id, username, f_name, l_name FROM users ORDER BY username")
    except Exception as e:
        st.error(f"DB error: {e}"); st.stop()

    if not ulist:
        st.info("No users found."); st.stop()

    uopts = {f"[{u['user_id']}] {u['username']} — {u['f_name']} {u['l_name']}": u["user_id"] for u in ulist}
    sel   = st.selectbox("Select User to Edit", list(uopts))
    uid   = uopts[sel]

    try:
        u = execute_query("SELECT * FROM users WHERE user_id=%s", (uid,))[0]
    except Exception as e:
        st.error(f"Error: {e}"); st.stop()

    with st.form("edit_user"):
        c1, c2, c3 = st.columns(3)
        with c1:
            e_fname  = st.text_input("First Name", value=u.get("f_name",""))
            e_lname  = st.text_input("Last Name",  value=u.get("l_name",""))
            e_age    = st.number_input("Age", min_value=0, max_value=120,
                                       value=int(u["age"]) if u.get("age") else 0)
        with c2:
            e_gender = st.selectbox("Gender", ["—","Male","Female","Other"],
                                    index=["—","Male","Female","Other"].index(
                                        u.get("gender") or "—"))
            e_mobile = st.text_input("Mobile No", value=u.get("mobile_no","") or "")
            e_email  = st.text_input("Email",     value=u.get("email",""))
        with c3:
            e_city   = st.text_input("City",      value=u.get("city","")  or "")
            e_state  = st.text_input("State",     value=u.get("state","") or "")
            e_pin    = st.text_input("Pin Code",  value=u.get("pin_code","") or "")

        bu1, bu2 = st.columns(2)
        with bu1: upd  = st.form_submit_button("💾 Update Row",  use_container_width=True)
        with bu2: del_ = st.form_submit_button("🗑️ Delete Row",  use_container_width=True)

    if upd:
        try:
            execute_query("""
                UPDATE users
                SET f_name=%s, l_name=%s, age=%s, gender=%s,
                    mobile_no=%s, email=%s, city=%s, state=%s, pin_code=%s
                WHERE user_id=%s
            """, (e_fname, e_lname, e_age,
                  None if e_gender=="—" else e_gender,
                  e_mobile or None, e_email,
                  e_city or None, e_state or None, e_pin or None,
                  uid), fetch=False)
            st.success("✅ Row updated."); st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

    if del_:
        try:
            execute_query("DELETE FROM users WHERE user_id=%s", (uid,), fetch=False)
            st.success("✅ Row deleted."); st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")
