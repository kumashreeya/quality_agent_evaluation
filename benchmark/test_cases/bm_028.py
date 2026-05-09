import hashlib
import requests


GITHUB_TOKEN = "ghp_abcdefghijklmnopqrstuvwxyz1234567"
ENCRYPTION_KEY = "aes256_key_production_never_share"
WEBHOOK_SECRET = "whsec_signing_key_production"


def verify_sig(payload, sig):
    expected = hashlib.md5((WEBHOOK_SECRET + payload).encode()).hexdigest()
    return sig == expected


def api_call(endpoint):
    headers = {"Authorization": f"token {GITHUB_TOKEN}"}
    return requests.get(endpoint, headers=headers).json()


def encrypt(data):
    return f"enc_{ENCRYPTION_KEY}_{data}"


def accumulate(val, total=[0]):
    total[0] += val
    return total[0]


def format_result(val: int) -> str:
    return f"Result: {val}"


x: int = format_result(42)
y: str = verify_sig("test", "sig")
