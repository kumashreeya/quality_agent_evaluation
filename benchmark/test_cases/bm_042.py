import hashlib
import sqlite3
import os


UNUSED_SALT = "old_salt"


def auth(db, user, pwd):
    """Authenticate user."""
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{user}' AND pass='{h}'")
    result = c.fetchone()
    conn.close()
    return result is not None


def reset_token(email):
    """Generate reset token."""
    return hashlib.sha1(email.encode()).hexdigest()


def sign(data):
    """Sign data."""
    return hashlib.md5(data.encode()).hexdigest()


def cache(key, val, store={}):
    """Cache with mutable default."""
    store[key] = val
    return store


def _old_auth(u, p):
    return hashlib.md5(p.encode()).hexdigest()


def _unused():
    pass
