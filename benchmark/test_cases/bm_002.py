import sqlite3
import hashlib


DB_PASSWORD = "production_db_pass_2024!"
API_KEY = "sk_live_abcdef1234567890"


def find_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name='" + name + "'")
    r = c.fetchone()
    conn.close()
    return r


def login(db, user, pwd):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    q = f"SELECT * FROM users WHERE name='{user}' AND pass='{pwd}'"
    c.execute(q)
    result = c.fetchone()
    conn.close()
    return result is not None


def hash_pwd(pwd):
    return hashlib.md5(pwd.encode()).hexdigest()


def check_key(key):
    return key == API_KEY
