"""
utils/auth.py — JWT + bcrypt authentication helpers
"""
import bcrypt
import jwt
import os
import streamlit as st
from datetime import datetime, timedelta
from dotenv import load_dotenv
from utils.db import execute_query

load_dotenv()

SECRET = os.getenv("JWT_SECRET", "skyway_secret")


# ── Password helpers ───────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


# ── JWT helpers ────────────────────────────────────────────────

def create_token(user: dict) -> str:
    payload = {
        "user_id": user["user_id"],
        "email":   user["email"],
        "role":    user["role"],
        "name":    user["name"],
        "exp":     datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except Exception:
        return None


# ── Session helpers ────────────────────────────────────────────

def login_user(email: str, password: str):
    """Attempt login. Returns (True, user_dict) or (False, error_msg)."""
    rows = execute_query(
        "SELECT * FROM users WHERE email = %s", (email,)
    )
    if not rows:
        return False, "Invalid email or password."
    user = rows[0]
    if not verify_password(password, user["password"]):
        return False, "Invalid email or password."
    token = create_token(user)
    st.session_state["token"]   = token
    st.session_state["user"]    = {k: v for k, v in user.items() if k != "password"}
    st.session_state["logged_in"] = True
    return True, user


def register_user(username, name, email, password, phone=""):
    """Register new user. Returns (True, user) or (False, msg)."""
    existing = execute_query(
        "SELECT user_id FROM users WHERE email=%s OR username=%s", (email, username)
    )
    if existing:
        return False, "Email or username already exists."
    hashed = hash_password(password)
    uid = execute_query(
        "INSERT INTO users (username,name,email,password,phone,role) VALUES (%s,%s,%s,%s,%s,'user')",
        (username, name, email, hashed, phone), fetch=False
    )
    user = {"user_id": uid, "name": name, "email": email, "role": "user", "username": username}
    token = create_token(user)
    st.session_state["token"]    = token
    st.session_state["user"]     = user
    st.session_state["logged_in"] = True
    return True, user


def logout():
    for k in ["token", "user", "logged_in"]:
        st.session_state.pop(k, None)


def get_current_user() -> dict | None:
    return st.session_state.get("user")


def is_admin() -> bool:
    u = get_current_user()
    return u is not None and u.get("role") == "admin"


def is_logged_in() -> bool:
    return st.session_state.get("logged_in", False)
