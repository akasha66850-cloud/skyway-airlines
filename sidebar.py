"""
sidebar.py — Left sidebar navigation for SkyWay Airline (Streamlit 1.35).

MANDATORY call order per page:
  1. st.set_page_config(...)          # FIRST streamlit call
  2. from styles  import inject_css
  3. from sidebar import render_sidebar
  4. inject_css()
  5. render_sidebar()
"""
import streamlit as st


def render_sidebar():
    """Render the full sidebar. Must be called after inject_css()."""

    with st.sidebar:
        # ── Brand header ──────────────────────────────────
        st.markdown(
            """<div style="padding:1.1rem 0 .9rem;
                  border-bottom:1px solid rgba(255,255,255,.25);
                  margin-bottom:.3rem;">
              <span style="font-size:1.15rem;font-weight:800;
                    color:#fff;letter-spacing:.02em;">
                ✈ SKYWAY AIRLINE
              </span><br>
              <span style="font-size:.68rem;color:rgba(255,255,255,.6);
                    letter-spacing:.07em;text-transform:uppercase;">
                Database Showcase
              </span>
            </div>""",
            unsafe_allow_html=True,
        )

        # ── Section label helper ───────────────────────────
        def sec(txt):
            st.markdown(
                f"""<div style="font-size:.62rem;font-weight:800;
                      color:rgba(255,255,255,.55);text-transform:uppercase;
                      letter-spacing:.12em;padding:.65rem 0 .15rem;">
                  {txt}
                </div>""",
                unsafe_allow_html=True,
            )

        # ── Navigation links ───────────────────────────────
        sec("Main")
        st.page_link("app.py",                   label="🏠  Home — Ongoing Flights")

        sec("Database Tables")
        st.page_link("pages/1_Flights.py",        label="✈  Flights")
        st.page_link("pages/2_Airlines.py",       label="🏢  Airlines")
        st.page_link("pages/3_Classes.py",        label="💺  Classes & Fares")
        st.page_link("pages/4_Users.py",          label="👥  Users")
        st.page_link("pages/5_Tickets.py",        label="🎫  Tickets")
        st.page_link("pages/6_Payments.py",       label="💳  Payments")

        sec("Operations")
        st.page_link("pages/7_Book_Tickets.py",   label="📋  Book Tickets")
        st.page_link("pages/8_Cancel_Ticket.py",  label="❌  Cancel Ticket")

        sec("Insights")
        st.page_link("pages/9_Reviews.py",        label="⭐  Customer Reviews")
        st.page_link("pages/10_Reports.py",       label="📊  Reports & Stats")

        # ── Info card ──────────────────────────────────────
        st.markdown(
            """<div style="margin-top:.8rem;padding:.7rem .9rem;
                  background:rgba(255,255,255,.12);border-radius:6px;
                  font-size:.72rem;color:rgba(255,255,255,.8);
                  line-height:1.75;border:1px solid rgba(255,255,255,.2);">
              <strong style="color:#fff;">Tables:</strong><br>
              users · airlines · flights<br>
              classes · tickets · payments
            </div>""",
            unsafe_allow_html=True,
        )
