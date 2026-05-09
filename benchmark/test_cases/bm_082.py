"""User management with SQL, secrets, and type issues."""
import sqlite3
import hashlib


USER_SECRET = "user_svc_secret_key_prod"


def create(db, name, email, pwd):
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO users (name, email, pwd) VALUES ('{name}', '{email}', '{h}')")
    conn.commit()
    conn.close()


def find(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name='" + name + "'")
    return c.fetchone()


def verify(db, name, pwd):
    user = find(db, name)
    if user:
        return user[3] == hashlib.md5(pwd.encode()).hexdigest()
    return False


def format_user(name: str, email: str) -> dict:
    return {"name": name, "email": email}


result: str = format_user("Alice", "alice@co.com")
