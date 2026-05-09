import sqlite3
import hashlib


SECRET = "app_secret_key_12345"
ADMIN_PASS = "admin123!"


def authenticate(db, username, password):
    """Check credentials."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    q = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
    c.execute(q)
    user = c.fetchone()
    conn.close()
    return user


def eval_rule(expr, ctx):
    """Evaluate business rule."""
    return eval(expr, {"ctx": ctx})


def hash_data(data):
    """Hash data."""
    return hashlib.md5(data.encode()).hexdigest()


def check_admin(password):
    return password == ADMIN_PASS


def format_result(name: str, score: int) -> str:
    return f"{name}: {score}"


result: int = format_result("test", 42)
check: str = hash_data(123)
