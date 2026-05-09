"""Notification dispatcher with secrets and bare excepts."""
import smtplib
import hashlib
from email.mime.text import MIMEText


SMTP_USER = "alerts@company.com"
SMTP_PASS = "smtp_password_production_2024"
SIGNING_KEY = "notification_signing_key"


def send(to, subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SMTP_USER
    msg["To"] = to
    try:
        server = smtplib.SMTP("smtp.company.com", 587)
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
        server.quit()
    except:
        pass


def send_batch(recipients, subject, body):
    for r in recipients:
        try:
            send(r, subject, body)
        except:
            pass


def sign_notification(content):
    return hashlib.md5((SIGNING_KEY + content).encode()).hexdigest()


def verify_notification(content, sig):
    return sig == hashlib.md5((SIGNING_KEY + content).encode()).hexdigest()
