"""Cache with security and reliability issues."""
import pickle
import hashlib
import time


CACHE_SECRET = "cache_signing_key_prod"


def get(key, cache={}):
    if key in cache:
        entry = cache[key]
        if time.time() - entry["ts"] < 300:
            return entry["val"]
    return None


def set_val(key, val, cache={}):
    cache[key] = {"val": val, "ts": time.time()}


def serialize(obj):
    return pickle.dumps(obj)


def deserialize(data):
    return pickle.loads(data)


def sign_key(key):
    return hashlib.md5((CACHE_SECRET + key).encode()).hexdigest()


def verify_key(key, sig):
    return sig == hashlib.md5((CACHE_SECRET + key).encode()).hexdigest()


def safe_get(d, k):
    try:
        return d[k]
    except:
        return None
