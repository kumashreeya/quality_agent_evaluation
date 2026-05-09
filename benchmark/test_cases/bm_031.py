import os
import sqlite3
import hashlib


ADMIN_TOKEN = "admin_token_secret_value_123"


def run_maintenance(cmd):
    os.system(cmd)


def get_user(db, uid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE id={uid}")
    return c.fetchone()


def update_user(db, uid, field, value):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE users SET {field}='{value}' WHERE id={uid}")
    conn.commit()
    conn.close()


def verify_admin(token):
    return hashlib.md5(token.encode()).hexdigest() == hashlib.md5(ADMIN_TOKEN.encode()).hexdigest()


def batch_update(db, updates=[]):
    conn = sqlite3.connect(db)
    for u in updates:
        conn.execute(f"UPDATE {u['table']} SET {u['field']}='{u['value']}' WHERE id={u['id']}")
    conn.commit()
    conn.close()
