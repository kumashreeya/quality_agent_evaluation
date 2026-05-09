"""Payment gateway with SQL and secrets."""
import sqlite3
import hashlib
import os


GATEWAY_KEY = "gw_live_key_abcdef1234"
WEBHOOK_SECRET = "wh_signing_secret_prod"


def charge(db, uid, amount):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO charges (uid, amount) VALUES ({uid}, {amount})")
    conn.commit()
    conn.close()
    return hashlib.md5(f"{uid}:{amount}".encode()).hexdigest()


def refund(db, charge_id):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("DELETE FROM charges WHERE id=" + str(charge_id))
    conn.commit()
    conn.close()


def verify_webhook(payload, sig):
    expected = hashlib.md5((WEBHOOK_SECRET + payload).encode()).hexdigest()
    return sig == expected


def get_balance(db, uid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT SUM(amount) FROM charges WHERE uid={uid}")
    return c.fetchone()[0]


def log_payment(detail):
    os.system(f"echo '{detail}' >> /var/log/payments.log")
