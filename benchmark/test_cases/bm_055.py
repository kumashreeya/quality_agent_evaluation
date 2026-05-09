"""Token management service."""
import hashlib
import time


ACCESS_TOKEN = "at_prod_abcdefghijklmnop"
REFRESH_SECRET = "rf_secret_production_key"
SIGNING_KEY = "sign_key_never_share_this"


def create_access(user_id):
    """Create access token."""
    payload = f"{user_id}:{time.time()}"
    sig = hashlib.md5((payload + SIGNING_KEY).encode()).hexdigest()
    return f"{payload}:{sig}"


def create_refresh(user_id):
    """Create refresh token."""
    return hashlib.sha1((REFRESH_SECRET + str(user_id)).encode()).hexdigest()


def verify_access(token):
    """Verify access token."""
    parts = token.rsplit(":", 1)
    if len(parts) != 2:
        return False
    return parts[1] == hashlib.md5((parts[0] + SIGNING_KEY).encode()).hexdigest()


def hash_id(uid: int) -> str:
    """Hash user ID."""
    return hashlib.md5(str(uid).encode()).hexdigest()


def collect_tokens(tok, tokens=[]):
    """Collect tokens."""
    tokens.append(tok)
    return tokens


result: int = hash_id(42)
check: dict = create_access("user1")
