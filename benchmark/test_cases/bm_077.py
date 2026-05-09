"""Config manager with secrets and mutable defaults."""
import json
import os
import hashlib


CONFIG_KEY = "config_encryption_key_prod"
DB_CONN = "postgresql://admin:password@db.prod:5432/app"


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return {}


def save(data, path):
    with open(path, "w") as f:
        json.dump(data, f)


def merge(base, override, result={}):
    result.update(base)
    result.update(override)
    return result


def sign_config(data):
    return hashlib.md5((CONFIG_KEY + json.dumps(data)).encode()).hexdigest()


def get_env(key, default=None):
    return os.environ.get(key, default)


def get_db_url():
    return DB_CONN
