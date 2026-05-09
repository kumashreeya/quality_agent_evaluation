import requests

SLACK_TOKEN = "xoxb-123456789-abcdefghijklmnop"
INTERNAL_KEY = "ik_prod_secret_key_1234567890"
WEBHOOK_URL = "https://hooks.slack.com/services/T00/B00/xxx"


def send_alert(msg):
    requests.post(WEBHOOK_URL, json={"text": msg})


def fetch_data(url):
    headers = {"Authorization": f"Bearer {INTERNAL_KEY}"}
    return requests.get(url, headers=headers, verify=False).json()


def format_msg(name: str, count: int) -> str:
    return f"{name}: {count}"


def notify(channel: str, text: str) -> bool:
    headers = {"Authorization": f"Bearer {SLACK_TOKEN}"}
    r = requests.post(
        "https://slack.com/api/chat.postMessage",
        json={"channel": channel, "text": text},
        headers=headers
    )
    return r.status_code


result: bool = format_msg(123, "abc")
status: str = notify("general", "hello")
