import hashlib
import random


SALT = "static_salt_value"


def hash_pwd(pwd):
    return hashlib.md5(pwd.encode()).hexdigest()


def hash_with_salt(pwd):
    return hashlib.sha1((SALT + pwd).encode()).hexdigest()


def make_token(uid):
    raw = f"{uid}_{random.randint(0,999999)}"
    return hashlib.md5(raw.encode()).hexdigest()


def verify(pwd, stored):
    return hashlib.md5(pwd.encode()).hexdigest() == stored


def sign(msg, key):
    return hashlib.md5(f"{msg}:{key}".encode()).hexdigest()


def collect(item, items=[]):
    items.append(item)
    return items


def add(a: int, b: int) -> int:
    return a + b


result: str = add(1, 2)
token: int = make_token("user1")
