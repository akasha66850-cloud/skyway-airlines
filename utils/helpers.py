"""
utils/helpers.py — Shared formatting helpers
"""
import random
import string
import datetime


def fmt_currency(amount) -> str:
    try:
        return f"₹{float(amount):,.0f}"
    except (TypeError, ValueError):
        return "₹0"


def fmt_time(val) -> str:
    """Format time/datetime → HH:MM AM/PM"""
    if val is None:
        return "—"
    if isinstance(val, (datetime.datetime, datetime.time)):
        h, m = val.hour, val.minute
    elif isinstance(val, datetime.timedelta):
        total = int(val.total_seconds())
        h, m = (total // 3600) % 24, (total % 3600) // 60
    else:
        try:
            parts = str(val).split(":")
            h, m = int(parts[0]) % 24, int(parts[1])
        except Exception:
            return str(val)
    ampm = "PM" if h >= 12 else "AM"
    return f"{h % 12 or 12}:{m:02d} {ampm}"


def fmt_date(val) -> str:
    if val is None:
        return "—"
    if isinstance(val, datetime.datetime):
        return val.strftime("%d %b %Y")
    if isinstance(val, datetime.date):
        return val.strftime("%d %b %Y")
    try:
        return datetime.datetime.fromisoformat(str(val)).strftime("%d %b %Y")
    except Exception:
        return str(val)


def fmt_datetime(val) -> str:
    if val is None:
        return "—"
    if isinstance(val, datetime.datetime):
        return val.strftime("%d %b %Y, %I:%M %p")
    if isinstance(val, datetime.timedelta):
        base = datetime.datetime(2000, 1, 1) + val
        return base.strftime("%I:%M %p")
    try:
        return datetime.datetime.fromisoformat(str(val)).strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return str(val)


def generate_pnr() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def generate_txn_id() -> str:
    return "TXN" + "".join(random.choices(string.digits + string.ascii_uppercase, k=14))


def status_emoji(status: str) -> str:
    return {
        "confirmed": "✅", "cancelled": "❌", "pending": "⏳",
        "success": "✅",   "failed": "❌",   "refunded": "↩️",
        "scheduled":"🟢",  "delayed":"🟡",   "completed":"✔️",
    }.get(status, "⚪")
