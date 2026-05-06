"""
utils/db.py — MySQL database connection utility
"""
import mysql.connector
from mysql.connector import pooling
import os
from dotenv import load_dotenv

load_dotenv()

# ── Connection pool ────────────────────────────────────────────
_pool = None

def get_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="skyway_pool",
            pool_size=5,
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password="Akash10071845",
            database=os.getenv("DB_NAME", "airline_reservation"),
            autocommit=False,
            charset="utf8mb4",
        )
    return _pool


def get_connection():
    """Get a connection from the pool."""
    return get_pool().get_connection()


def execute_query(query: str, params=None, fetch=True, many=False):
    """
    Execute a query and optionally return results.
    fetch=True  → returns list of dicts
    fetch=False → returns lastrowid
    many=True   → executemany with params as list of tuples
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        if many:
            cursor.executemany(query, params or [])
        else:
            cursor.execute(query, params or ())

        if fetch:
            result = cursor.fetchall()
            return result
        else:
            conn.commit()
            return cursor.lastrowid
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


def execute_transaction(queries: list):
    """
    Execute multiple (query, params) tuples as a single transaction.
    Returns list of lastrowid for each statement.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    results = []
    try:
        for query, params in queries:
            cursor.execute(query, params or ())
            results.append(cursor.lastrowid)
        conn.commit()
        return results
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()
