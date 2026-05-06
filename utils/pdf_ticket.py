"""
utils/pdf_ticket.py
Generate a professional boarding-pass style PDF ticket.
Uses only reportlab (no external fonts needed).

Usage:
    from utils.pdf_ticket import generate_ticket_pdf
    pdf_bytes = generate_ticket_pdf(ticket_data)
    st.download_button("Download PDF", pdf_bytes, file_name="ticket.pdf", mime="application/pdf")

ticket_data dict keys:
    pnr_no, passenger_name, passenger_age, passenger_gender,
    seat_no, class_type, travel_date, status,
    flight_no, flight_name, source, source_code,
    destination, destination_code, dep_time, arr_time, duration,
    airline_name, airline_code, contact_no,
    user_name, user_email, user_phone,
    transaction_id, payment_mode, amount, payment_status, payment_date
"""

import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import Flowable


# ── Colour palette ──────────────────────────────────────────────
NAVY       = colors.HexColor("#0d4f82")
BLUE       = colors.HexColor("#1a6faf")
BLUE_LIGHT = colors.HexColor("#dbeafe")
BLUE_PALE  = colors.HexColor("#f0f7ff")
WHITE      = colors.white
BLACK      = colors.HexColor("#0d2b45")
MUTED      = colors.HexColor("#5a7fa8")
GREEN      = colors.HexColor("#15803d")
GREEN_BG   = colors.HexColor("#dcfce7")
RED        = colors.HexColor("#b91c1c")
RED_BG     = colors.HexColor("#fee2e2")
BORDER     = colors.HexColor("#b3d4ef")
YELLOW_BG  = colors.HexColor("#fef9c3")
YELLOW     = colors.HexColor("#92400e")


# ── Diagonal stripe separator flowable ─────────────────────────
class DashedLine(Flowable):
    def __init__(self, width, dash=(6, 4)):
        super().__init__()
        self.width  = width
        self.height = 1
        self._dash  = dash

    def draw(self):
        self.canv.saveState()
        self.canv.setDash(*self._dash)
        self.canv.setStrokeColor(BORDER)
        self.canv.setLineWidth(0.8)
        self.canv.line(0, 0, self.width, 0)
        self.canv.restoreState()


# ── Helper: safe string ─────────────────────────────────────────
def _s(val, fallback="—"):
    if val is None:
        return fallback
    s = str(val).strip()
    return s if s else fallback


def _fmt_dt(val):
    if val is None:
        return "—"
    if isinstance(val, datetime.datetime):
        return val.strftime("%d %b %Y  %I:%M %p")
    if isinstance(val, datetime.date):
        return val.strftime("%d %b %Y")
    try:
        return datetime.datetime.fromisoformat(str(val)).strftime("%d %b %Y  %I:%M %p")
    except Exception:
        return str(val)


def _fmt_date(val):
    if val is None:
        return "—"
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%d %b %Y")
    try:
        return datetime.datetime.fromisoformat(str(val)).strftime("%d %b %Y")
    except Exception:
        return str(val)


def _fmt_money(val):
    try:
        return f"Rs. {float(val):,.2f}"
    except Exception:
        return "Rs. 0.00"


# ── Status badge colours ────────────────────────────────────────
def _status_colors(status):
    s = str(status).lower()
    if s == "confirmed":  return GREEN,   GREEN_BG
    if s == "cancelled":  return RED,     RED_BG
    if s == "success":    return GREEN,   GREEN_BG
    if s == "failed":     return RED,     RED_BG
    if s == "refunded":   return MUTED,   BLUE_PALE
    return YELLOW, YELLOW_BG


# ══════════════════════════════════════════════════════════════
#  MAIN FUNCTION
# ══════════════════════════════════════════════════════════════

def generate_ticket_pdf(d: dict) -> bytes:
    """
    Build and return PDF bytes for one ticket.
    d = ticket_data dict (see module docstring).
    """
    buf = io.BytesIO()
    W, H = A4          # 595.27 x 841.89 pts
    margin = 18 * mm

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=margin, rightMargin=margin,
        topMargin=12 * mm, bottomMargin=12 * mm,
    )

    usable = W - 2 * margin   # ≈ 159 mm ≈ 451 pts
    styles = getSampleStyleSheet()

    # ── Custom paragraph styles ────────────────────────────────
    def sty(name, **kw):
        base = kw.pop("base", "Normal")
        s = ParagraphStyle(name, parent=styles[base], **kw)
        return s

    s_title   = sty("Title2",   fontSize=20, fontName="Helvetica-Bold",
                    textColor=WHITE,   alignment=TA_CENTER, spaceAfter=2)
    s_sub     = sty("Sub",      fontSize=9,  fontName="Helvetica",
                    textColor=colors.HexColor("#b3d4ef"), alignment=TA_CENTER)
    s_label   = sty("Label",    fontSize=7,  fontName="Helvetica-Bold",
                    textColor=MUTED,   spaceBefore=2, spaceAfter=1,
                    leading=9)
    s_value   = sty("Value",    fontSize=11, fontName="Helvetica-Bold",
                    textColor=BLACK,   spaceAfter=4, leading=14)
    s_value_sm= sty("ValueSm",  fontSize=9,  fontName="Helvetica",
                    textColor=BLACK,   spaceAfter=3, leading=12)
    s_route   = sty("Route",    fontSize=28, fontName="Helvetica-Bold",
                    textColor=NAVY,    alignment=TA_CENTER, leading=32)
    s_arrow   = sty("Arrow",    fontSize=18, fontName="Helvetica",
                    textColor=BLUE,    alignment=TA_CENTER)
    s_section = sty("Section",  fontSize=8,  fontName="Helvetica-Bold",
                    textColor=WHITE,   spaceAfter=6, spaceBefore=4)
    s_footer  = sty("Footer",   fontSize=7,  fontName="Helvetica",
                    textColor=MUTED,   alignment=TA_CENTER)
    s_pnr     = sty("PNR",      fontSize=22, fontName="Helvetica-Bold",
                    textColor=BLUE,    alignment=TA_CENTER, spaceAfter=2)
    s_pnr_lbl = sty("PNRlbl",   fontSize=8,  fontName="Helvetica",
                    textColor=MUTED,   alignment=TA_CENTER)
    s_city    = sty("City",     fontSize=11, fontName="Helvetica",
                    textColor=MUTED,   alignment=TA_CENTER)

    # ── Shorthand ──────────────────────────────────────────────
    def lv(label, value):
        """Two stacked paragraphs: small label + bold value."""
        return [Paragraph(label.upper(), s_label),
                Paragraph(_s(value), s_value_sm)]

    story = []

    # ══════════════════════════════════════════════════════════
    # SECTION 1 — HEADER BANNER
    # ══════════════════════════════════════════════════════════
    header_data = [[
        Paragraph("SKYWAY AIRLINES", s_title),
    ]]
    header_tbl = Table(header_data, colWidths=[usable])
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), NAVY),
        ("ROUNDEDCORNERS", [6]),
        ("TOPPADDING",   (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LEFTPADDING",  (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(header_tbl)

    sub_data = [[Paragraph("Electronic Boarding Pass / E-Ticket", s_sub)]]
    sub_tbl  = Table(sub_data, colWidths=[usable])
    sub_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), BLUE),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 7),
    ]))
    story.append(sub_tbl)
    story.append(Spacer(1, 10))

    # ══════════════════════════════════════════════════════════
    # SECTION 2 — ROUTE + PNR
    # ══════════════════════════════════════════════════════════
    src_code = _s(d.get("source_code"))
    dst_code = _s(d.get("destination_code"))
    src_city = _s(d.get("source"))
    dst_city = _s(d.get("destination"))

    route_data = [
        [
            Paragraph(src_code, s_route),
            Paragraph("✈", s_arrow),
            Paragraph(dst_code, s_route),
        ],
        [
            Paragraph(src_city, s_city),
            Paragraph("", s_city),
            Paragraph(dst_city, s_city),
        ],
    ]
    col3 = usable / 3
    route_tbl = Table(route_data, colWidths=[col3, col3, col3])
    route_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), BLUE_PALE),
        ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))

    # PNR box
    ts_color, ts_bg = _status_colors(d.get("status", "confirmed"))
    pnr_data = [
        [Paragraph(_s(d.get("pnr_no")), s_pnr)],
        [Paragraph("BOOKING REFERENCE (PNR)", s_pnr_lbl)],
        [Paragraph(
            f'<font color="#{ts_color.hexval()[2:]}"><b>{_s(d.get("status","confirmed")).upper()}</b></font>',
            sty("PNRst", fontSize=9, fontName="Helvetica-Bold",
                alignment=TA_CENTER, textColor=ts_color)
        )],
    ]
    pnr_tbl = Table(pnr_data, colWidths=[usable])
    pnr_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), ts_bg),
        ("BOX",          (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING",   (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))

    # Side-by-side: route (65%) | PNR (35%)
    combo = Table(
        [[route_tbl, pnr_tbl]],
        colWidths=[usable * 0.62, usable * 0.38],
    )
    combo.setStyle(TableStyle([
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ("INNERGRID",    (0, 0), (-1, -1), 4, WHITE),
    ]))
    story.append(combo)
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION LABEL HELPER
    # ══════════════════════════════════════════════════════════
    def section_label(text):
        tbl = Table([[Paragraph(text.upper(), s_section)]], colWidths=[usable])
        tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, -1), BLUE),
            ("TOPPADDING",   (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
            ("LEFTPADDING",  (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        return tbl

    # ── cell builder ──────────────────────────────────────────
    def cell(label, value, align=TA_LEFT):
        lbl_s = sty(f"L{label}", fontSize=7, fontName="Helvetica-Bold",
                    textColor=MUTED, leading=9, alignment=align)
        val_s = sty(f"V{label}", fontSize=10, fontName="Helvetica-Bold",
                    textColor=BLACK, leading=13, alignment=align)
        return [Paragraph(label.upper(), lbl_s),
                Paragraph(_s(value), val_s)]

    def info_row(cells_data, col_ratios=None):
        """Build a shaded info row from list of (label, value) tuples."""
        if col_ratios is None:
            col_ratios = [1] * len(cells_data)
        total = sum(col_ratios)
        col_w = [usable * r / total for r in col_ratios]
        data  = [[cell(l, v) for l, v in cells_data]]
        tbl   = Table(data, colWidths=col_w)
        tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, -1), BLUE_PALE),
            ("BOX",          (0, 0), (-1, -1), 0.5, BORDER),
            ("INNERGRID",    (0, 0), (-1, -1), 0.3, BORDER),
            ("TOPPADDING",   (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 7),
            ("LEFTPADDING",  (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ]))
        return tbl

    # ══════════════════════════════════════════════════════════
    # SECTION 3 — FLIGHT DETAILS
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Flight Details"))
    story.append(info_row([
        ("Flight No",   d.get("flight_no")),
        ("Flight Name", d.get("flight_name")),
        ("Airline",     d.get("airline_name")),
        ("Airline Code",d.get("airline_code")),
    ], [1, 2, 2, 1]))
    story.append(Spacer(1, 2))
    story.append(info_row([
        ("Departure",   _fmt_dt(d.get("dep_time"))),
        ("Arrival",     _fmt_dt(d.get("arr_time"))),
        ("Duration",    d.get("duration")),
        ("Status",      d.get("flight_status", "scheduled")),
    ], [2, 2, 1, 1]))
    story.append(Spacer(1, 2))
    story.append(info_row([
        ("From (Origin)",      f"{_s(d.get('source'))}  ({_s(d.get('source_code'))})"),
        ("To (Destination)",   f"{_s(d.get('destination'))}  ({_s(d.get('destination_code'))})"),
        ("Travel Date",        _fmt_date(d.get("travel_date"))),
    ], [2, 2, 1.5]))
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION 4 — PASSENGER DETAILS
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Passenger Details"))
    story.append(info_row([
        ("Passenger Name",  d.get("passenger_name")),
        ("Age",             d.get("passenger_age")),
        ("Gender",          d.get("passenger_gender")),
    ], [3, 1, 1]))
    story.append(Spacer(1, 2))
    story.append(info_row([
        ("Seat Number",  d.get("seat_no")),
        ("Class",        d.get("class_type")),
        ("Ticket Status",d.get("status", "confirmed")),
    ], [1, 1.5, 1.5]))
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION 5 — BOOKING USER
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Booking Account Details"))
    story.append(info_row([
        ("Account Name",  d.get("user_name")),
        ("Email Address", d.get("user_email")),
        ("Phone",         d.get("user_phone", "—")),
    ], [2, 3, 2]))
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION 6 — PAYMENT DETAILS
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Payment Details"))
    pay_color, pay_bg = _status_colors(d.get("payment_status", "success"))
    story.append(info_row([
        ("Transaction ID", d.get("transaction_id")),
        ("Payment Mode",   d.get("payment_mode")),
        ("Payment Status", d.get("payment_status", "success")),
    ], [3, 2, 1.5]))
    story.append(Spacer(1, 2))
    story.append(info_row([
        ("Amount Paid",   _fmt_money(d.get("amount", 0))),
        ("Payment Date",  _fmt_dt(d.get("payment_date"))),
    ], [1.5, 3]))
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION 7 — CLASS & FARE TABLE
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Fare & Class Summary"))
    fare_header = ["Class Type", "Seat No", "Base Fare", "Taxes (0%)", "Total Paid"]
    fare_row    = [
        _s(d.get("class_type")),
        _s(d.get("seat_no")),
        _fmt_money(d.get("amount", 0)),
        "Rs. 0.00",
        _fmt_money(d.get("amount", 0)),
    ]
    fare_tbl = Table(
        [fare_header, fare_row],
        colWidths=[usable * r for r in [0.22, 0.16, 0.22, 0.20, 0.20]],
    )
    fare_tbl.setStyle(TableStyle([
        # Header row
        ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  WHITE),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  8),
        ("ALIGN",         (0, 0), (-1, 0),  "CENTER"),
        # Data row
        ("BACKGROUND",    (0, 1), (-1, 1),  BLUE_PALE),
        ("FONTNAME",      (0, 1), (-1, 1),  "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, 1),  9),
        ("ALIGN",         (0, 1), (-1, 1),  "CENTER"),
        ("FONTNAME",      (-1, 1), (-1, 1), "Helvetica-Bold"),
        ("TEXTCOLOR",     (-1, 1), (-1, 1), BLUE),
        # Grid
        ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID",     (0, 0), (-1, -1), 0.3, BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(fare_tbl)
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # SECTION 8 — AIRLINE INFO
    # ══════════════════════════════════════════════════════════
    story.append(section_label("Airline Information"))
    story.append(info_row([
        ("Airline Name",    d.get("airline_name")),
        ("IATA Code",       d.get("airline_code")),
        ("Contact Helpline",d.get("contact_no", "—")),
    ], [3, 1, 2]))
    story.append(Spacer(1, 10))

    # ══════════════════════════════════════════════════════════
    # DASHED TEAR-OFF LINE
    # ══════════════════════════════════════════════════════════
    story.append(DashedLine(usable))
    story.append(Spacer(1, 6))

    # ══════════════════════════════════════════════════════════
    # BOARDING STUB (mini summary)
    # ══════════════════════════════════════════════════════════
    stub_data = [[
        Table([[Paragraph("BOARDING PASS STUB", sty("Bst", fontSize=7,
                fontName="Helvetica-Bold", textColor=MUTED))]],
              colWidths=[usable]),
    ]]
    stub_content = [
        [
            Table([[
                Paragraph(src_code, sty("Bsrc", fontSize=22,
                          fontName="Helvetica-Bold", textColor=NAVY, alignment=TA_CENTER)),
                Paragraph("→", sty("Barr", fontSize=14,
                          fontName="Helvetica", textColor=BLUE, alignment=TA_CENTER)),
                Paragraph(dst_code, sty("Bdst", fontSize=22,
                          fontName="Helvetica-Bold", textColor=NAVY, alignment=TA_CENTER)),
                Table([
                    [Paragraph("PASSENGER", sty("Bpl", fontSize=7, fontName="Helvetica-Bold",
                               textColor=MUTED))],
                    [Paragraph(_s(d.get("passenger_name")), sty("Bpv", fontSize=10,
                               fontName="Helvetica-Bold", textColor=BLACK))],
                ], colWidths=[usable * 0.28]),
                Table([
                    [Paragraph("SEAT", sty("Bsl", fontSize=7, fontName="Helvetica-Bold",
                               textColor=MUTED))],
                    [Paragraph(_s(d.get("seat_no")), sty("Bsv", fontSize=18,
                               fontName="Helvetica-Bold", textColor=BLUE))],
                ], colWidths=[usable * 0.10]),
                Table([
                    [Paragraph("CLASS", sty("Bcl", fontSize=7, fontName="Helvetica-Bold",
                               textColor=MUTED))],
                    [Paragraph(_s(d.get("class_type")), sty("Bcv", fontSize=10,
                               fontName="Helvetica-Bold", textColor=BLACK))],
                ], colWidths=[usable * 0.14]),
                Table([
                    [Paragraph("PNR", sty("Bpnrl", fontSize=7, fontName="Helvetica-Bold",
                               textColor=MUTED))],
                    [Paragraph(_s(d.get("pnr_no")), sty("Bpnrv", fontSize=10,
                               fontName="Helvetica-Bold", textColor=BLUE))],
                ], colWidths=[usable * 0.18]),
            ]], colWidths=[
                usable * 0.07, usable * 0.04, usable * 0.07,
                usable * 0.28, usable * 0.10, usable * 0.14, usable * 0.18,
            ]),
        ]
    ]
    stub_tbl = Table(stub_content, colWidths=[usable])
    stub_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), BLUE_PALE),
        ("BOX",          (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING",   (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 10),
        ("LEFTPADDING",  (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(stub_tbl)
    story.append(Spacer(1, 8))

    # ══════════════════════════════════════════════════════════
    # FOOTER
    # ══════════════════════════════════════════════════════════
    gen_time = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
    story.append(Paragraph(
        f"Generated on {gen_time}  |  SkyWay Airlines — Database Showcase Project  |  "
        f"This is a computer-generated ticket and does not require a signature.",
        s_footer
    ))

    doc.build(story)
    return buf.getvalue()
