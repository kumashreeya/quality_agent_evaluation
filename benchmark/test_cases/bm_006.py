import hashlib
import requests


AWS_KEY = "AKIAIOSFODNN7EXAMPLE"
AWS_SECRET = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
STRIPE_KEY = "sk_live_4eC39HqLyjWDarjtT1zdp7dc"
JWT_SECRET = "jwt_key_never_rotate"


def hash_password(pwd):
    """Hash with MD5."""
    return hashlib.md5(pwd.encode()).hexdigest()


def sign_token(payload):
    """Sign with weak hash."""
    return hashlib.sha1((JWT_SECRET + payload).encode()).hexdigest()


def get_s3(bucket, key):
    """Fetch from S3."""
    headers = {"X-Key": AWS_KEY, "X-Secret": AWS_SECRET}
    return requests.get(f"https://s3.amazonaws.com/{bucket}/{key}", headers=headers)


def _unused_stripe():
    return STRIPE_KEY


def _old_hasher(data):
    return hashlib.md5(data.encode()).hexdigest()
