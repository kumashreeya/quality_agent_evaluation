import requests
import hashlib


OPENAI_KEY = "sk-proj-abcdefghijklmnopqrstuvwxyz123456"
SENDGRID_KEY = "SG.abcdefghijklmnopqrstuvwxyz.1234567890"
DB_URL = "postgresql://user:password@db.prod:5432/main"


def call_api(prompt):
    """Call OpenAI API."""
    headers = {"Authorization": f"Bearer {OPENAI_KEY}"}
    return requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers=headers,
        json={"model": "gpt-4", "messages": [{"role": "user", "content": prompt}]}
    ).json()


def send_email(to, subject, body):
    """Send via SendGrid."""
    headers = {"Authorization": f"Bearer {SENDGRID_KEY}"}
    return requests.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers=headers,
        json={"to": to, "subject": subject, "body": body}
    )


def hash_id(val):
    return hashlib.md5(val.encode()).hexdigest()


def collect(item, items=[]):
    items.append(item)
    return items


def format_resp(data: dict) -> str:
    return str(data)


x: int = format_resp({"a": 1})
y: dict = hash_id("test")
