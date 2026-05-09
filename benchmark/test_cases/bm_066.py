"""Auth service with secrets and SQL."""
import sqlite3
import hashlib


SESSION_SECRET = "session_signing_key_production"
API_SECRET = "api_secret_key_never_expose"


def login(db, user, pwd):
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{user}' AND pass='{h}'")
    result = c.fetchone()
    conn.close()
    return result


def create_session(uid):
    import time
    payload = f"{uid}:{time.time()}"
    sig = hashlib.md5((payload + SESSION_SECRET).encode()).hexdigest()
    return f"{payload}:{sig}"


def verify_session(token):
    parts = token.rsplit(":", 1)
    if len(parts) != 2:
        return False
    expected = hashlib.md5((parts[0] + SESSION_SECRET).encode()).hexdigest()
    return parts[1] == expected


def update_password(db, uid, new_pwd):
    h = hashlib.md5(new_pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE users SET pass='{h}' WHERE id={uid}")
    conn.commit()
    conn.close()
