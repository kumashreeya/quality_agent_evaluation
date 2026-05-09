import sqlite3
import hashlib

DB_SECRET = "db_signing_key_prod"


def count_orders_jan(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='jan'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_feb(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='feb'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_mar(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='mar'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_apr(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='apr'")
    result = c.fetchone()[0]
    conn.close()
    return result


def sign(data):
    return hashlib.md5((DB_SECRET + data).encode()).hexdigest()
