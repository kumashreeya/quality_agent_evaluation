import sqlite3
import hashlib
import smtplib
from email.mime.text import MIMEText


SMTP_PASS = "email_s3rvice_p@ss"
API_KEY = "ntfy_key_abcdef1234567890"


def get_recipients(db, group):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT email FROM users WHERE group_name='{group}'")
    results = c.fetchall()
    conn.close()
    return [r[0] for r in results]


def send_email(to, subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = "noreply@example.com"
    msg["To"] = to
    server = smtplib.SMTP("smtp.example.com", 587)
    server.login("noreply@example.com", SMTP_PASS)
    server.send_message(msg)
    server.quit()


def verify_token(token):
    return hashlib.md5(token.encode()).hexdigest()


def log_event(db, uid, msg):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(
        "INSERT INTO events (uid, msg) VALUES ("
        + str(uid) + ", '" + msg + "')"
    )
    conn.commit()
    conn.close()
