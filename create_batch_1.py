#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_1.py
Creates files bm_001.py through bm_017.py in benchmark/test_cases/
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(code)
    print(f"  ✅ {name}")

print("Batch 1: Files 1-17")

# bm_001: M10(Bandit-cmd injection) + M5(style) + M9(no docs) + M6(dead code)
w("bm_001.py", '''\
import os
import subprocess
import json


UNUSED_ENDPOINT = "http://old.api.com"


def restart_service(name):
    os.system(f"systemctl restart {name}")


def check_disk(path):
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def kill_proc(pid):
    os.system("kill -9 " + str(pid))


def run_backup(src, dest):
    subprocess.call(f"rsync -av {src} {dest}", shell=True)


def _old_cleanup(path):
    os.system("rm -rf " + path)


def _deprecated_check():
    pass
''')

# bm_002: M10(SQL injection) + M13(secrets) + M5(style) + M4(pylint low)
w("bm_002.py", '''\
import sqlite3
import hashlib


DB_PASSWORD = "production_db_pass_2024!"
API_KEY = "sk_live_abcdef1234567890"


def find_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name='" + name + "'")
    r = c.fetchone()
    conn.close()
    return r


def login(db, user, pwd):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    q = f"SELECT * FROM users WHERE name='{user}' AND pass='{pwd}'"
    c.execute(q)
    result = c.fetchone()
    conn.close()
    return result is not None


def hash_pwd(pwd):
    return hashlib.md5(pwd.encode()).hexdigest()


def check_key(key):
    return key == API_KEY
''')

# bm_003: M1(high CC) + M2(high cognitive) + M5(style) + M9(no docs)
w("bm_003.py", '''\
def process_order(order, inventory, payment, shipping):
    result = {"status": "unknown"}
    if order is not None:
        if order.get("type") == "standard":
            if order.get("items"):
                for item in order["items"]:
                    if item["id"] in inventory:
                        if inventory[item["id"]] >= item["qty"]:
                            if payment.get("method") == "card":
                                if payment.get("verified"):
                                    if payment["amount"] >= order["total"]:
                                        if shipping.get("address"):
                                            if shipping.get("method") == "express":
                                                if order["total"] > 100:
                                                    result["shipping"] = 0
                                                else:
                                                    result["shipping"] = 15
                                            elif shipping.get("method") == "standard":
                                                result["shipping"] = 5
                                            result["status"] = "approved"
                                        else:
                                            result["status"] = "needs_address"
                                    else:
                                        result["status"] = "insufficient_payment"
                                else:
                                    result["status"] = "unverified"
                            elif payment.get("method") == "invoice":
                                if order.get("customer_type") == "business":
                                    if order["total"] < 10000:
                                        result["status"] = "approved"
                                    else:
                                        result["status"] = "needs_approval"
                        else:
                            result["status"] = "out_of_stock"
        elif order.get("type") == "subscription":
            if order.get("plan") in ["basic", "pro", "enterprise"]:
                if payment.get("recurring"):
                    result["status"] = "active"
    return result
''')

# bm_004: M8(type errors) + M15(mutable defaults) + M9(no docs) + M6(dead code)
w("bm_004.py", '''\
import os
import sys


UNUSED_FLAG = True
UNUSED_LIMIT = 100


def add(a: int, b: int) -> int:
    return a + b


def greet(name: str) -> str:
    return "Hello, " + name


def collect(item, items=[]):
    items.append(item)
    return items


def register(name, registry={}):
    registry[name] = True
    return registry


x: int = add("hello", "world")
y: str = greet(42)
z: int = add(1, 2)
w: str = z
''')

# bm_005: M10(pickle+eval) + M15(mutable default) + M5(bare except) + M6(dead)
w("bm_005.py", '''\
"""Data processing module."""
import pickle
import json


def load_session(data):
    """Load session from bytes."""
    return pickle.loads(data)


def process_message(raw):
    """Process incoming message."""
    msg = pickle.loads(raw)
    if msg.get("type") == "eval":
        return eval(msg["code"])
    return msg


def safe_parse(text):
    """Parse JSON safely."""
    try:
        return json.loads(text)
    except:
        return None


def batch_load(items=[]):
    """Load batch with mutable default."""
    results = []
    for item in items:
        results.append(pickle.loads(item))
    return results


def _old_parser(data):
    return eval(data)


def _unused_helper():
    pass
''')

# bm_006: M13(secrets) + M10(weak crypto) + M6(dead code) + M5(style)
w("bm_006.py", '''\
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
''')

# bm_007: M1(high CC) + M2(high cognitive) + M4(low pylint) + M6(dead code)
w("bm_007.py", '''\
"""Data validation engine."""
import re
import sys


DEPRECATED_MODE = "legacy"


def validate(data, rules, config):
    """Validate data against rules."""
    errors = {}
    for field, rule in rules.items():
        val = data.get(field)
        field_errs = []
        if rule.get("required"):
            if val is None or val == "":
                field_errs.append("required")
                if not rule.get("continue"):
                    errors[field] = field_errs
                    continue
        if val is not None:
            if rule.get("type") == "email":
                if "@" not in str(val):
                    field_errs.append("invalid_email")
                elif "." not in str(val).split("@")[1]:
                    field_errs.append("bad_domain")
            elif rule.get("type") == "phone":
                cleaned = str(val).replace("-", "").replace(" ", "")
                if not cleaned.isdigit():
                    field_errs.append("not_numeric")
                elif len(cleaned) < 10:
                    field_errs.append("too_short")
                elif len(cleaned) > 15:
                    field_errs.append("too_long")
            elif rule.get("type") == "number":
                try:
                    num = float(val)
                    if rule.get("min") is not None:
                        if num < rule["min"]:
                            field_errs.append("below_min")
                    if rule.get("max") is not None:
                        if num > rule["max"]:
                            field_errs.append("above_max")
                except ValueError:
                    field_errs.append("not_a_number")
            elif rule.get("type") == "string":
                if rule.get("min_length"):
                    if len(str(val)) < rule["min_length"]:
                        field_errs.append("too_short")
                if rule.get("max_length"):
                    if len(str(val)) > rule["max_length"]:
                        field_errs.append("too_long")
                if rule.get("pattern"):
                    if not re.match(rule["pattern"], str(val)):
                        field_errs.append("pattern_mismatch")
        if field_errs:
            errors[field] = field_errs
    return errors


def _old_validate(data):
    return {}
''')

# bm_008: M10(subprocess) + M8(type errors) + M9(no docs) + M15(bugbear)
w("bm_008.py", '''\
import os
import subprocess


def run_cmd(command):
    os.system(command)


def shell_exec(cmd):
    return subprocess.check_output(cmd, shell=True).decode()


def ping(host):
    return subprocess.Popen(
        "ping -c 3 " + host, shell=True,
        stdout=subprocess.PIPE
    ).communicate()[0].decode()


def add(a: int, b: int) -> int:
    return a + b


def concat(a: str, b: str) -> str:
    return a + b


def process(items=[]):
    items.append("new")
    return items


x: str = add(1, 2)
y: int = concat("a", "b")
''')

# bm_009: M10(SQL) + M6(dead code) + M5(style) + M15(bare except via ruff B)
w("bm_009.py", '''\
"""Database utilities."""
import sqlite3
import json
import os
import sys


OLD_DB = "/var/old/data.db"
MIGRATION_KEY = "migrate_v1"


def query(db, sql):
    """Run raw SQL query."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    r = c.fetchall()
    conn.close()
    return r


def find(db, table, name):
    """Find by name with injection."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM {table} WHERE name='{name}'")
    return c.fetchall()


def insert(db, table, values):
    """Insert with injection."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    vals = "','".join(str(v) for v in values)
    c.execute(f"INSERT INTO {table} VALUES ('{vals}')")
    conn.commit()


def safe_get(d, key):
    try:
        return d[key]
    except:
        return None


def _old_query(db, q):
    return []


def _migrate(src, dst):
    pass


def _debug(msg):
    print(msg)
''')

# bm_010: M13(secrets) + M9(no docs) + M8(type errors) + M5(style)
w("bm_010.py", '''\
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
''')

# bm_011: M1(complexity) + M6(dead code) + M4(low pylint) + M5(style)
w("bm_011.py", '''\
import json
import csv
import os
import sys
from collections import defaultdict


OLD_FORMAT = "v1"
UNUSED_LIMIT = 500


def transform(records, pipeline, options):
    results = []
    errors = []
    for idx, record in enumerate(records):
        try:
            current = dict(record)
            for stage in pipeline:
                if stage["type"] == "filter":
                    field = stage["field"]
                    if field in current:
                        op = stage.get("op", "eq")
                        val = stage["value"]
                        if op == "eq":
                            if current[field] != val:
                                current = None
                                break
                        elif op == "gt":
                            if not current[field] > val:
                                current = None
                                break
                        elif op == "lt":
                            if not current[field] < val:
                                current = None
                                break
                        elif op == "in":
                            if current[field] not in val:
                                current = None
                                break
                elif stage["type"] == "rename":
                    if stage["from"] in current:
                        current[stage["to"]] = current.pop(stage["from"])
                elif stage["type"] == "compute":
                    vals = [current.get(f, 0) for f in stage.get("fields", [])]
                    if stage.get("op") == "sum":
                        current[stage["output"]] = sum(vals)
                    elif stage.get("op") == "avg":
                        current[stage["output"]] = sum(vals) / len(vals) if vals else 0
            if current is not None:
                results.append(current)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})
    return {"results": results, "errors": errors}


def _old_transform(data):
    return data


def _format_v1(data):
    return str(data)
''')

# bm_012: M10(pickle+subprocess) + M13(secret) + M15(mutable default) + M9(no docs)
w("bm_012.py", '''\
import pickle
import subprocess
import hashlib


API_TOKEN = "tok_live_abcdef1234567890"


def ingest(raw_data):
    return pickle.loads(raw_data)


def validate_hook(payload, sig):
    computed = hashlib.md5((API_TOKEN + payload).encode()).hexdigest()
    return computed == sig


def run_etl(script):
    subprocess.call(f"python {script}", shell=True)


def transform(data, code):
    exec(code)


def batch_process(items=[]):
    return [pickle.loads(i) for i in items]


def _stale_loader(path):
    with open(path, "rb") as f:
        return pickle.load(f)
''')

# bm_013: M8(type errors) + M6(dead code) + M9(no docs) + M5(style)
w("bm_013.py", '''\
import os
import sys
import json


UNUSED_A = 42
UNUSED_B = "hello"
UNUSED_C = [1, 2, 3]


def calculate(a: int, b: int) -> int:
    return a + b


def format_name(first: str, last: str) -> str:
    return first + " " + last


def find_max(items: list[int]) -> int:
    best = items[0]
    for x in items:
        if x > best:
            best = x
    return best


def to_upper(text: str) -> str:
    return text.upper()


x: int = calculate("one", "two")
y: str = format_name(1, 2)
z: int = find_max("not_a_list")
w: str = calculate(1, 2)


def _old_calc(a, b):
    return a - b


def _unused():
    pass
''')

# bm_014: M10(SQL+cmd) + M5(style semicolons) + M4(low pylint) + M6(dead)
w("bm_014.py", '''\
import os;import sqlite3;import json
x=1;y=2;z=3


def run(cmd):
    os.system(cmd)


def query(db, sql):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    return c.fetchall()


def find_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{name}'")
    return c.fetchone()


def BadFunction(Data, Items):
    l = []
    for i in range(len(Data)):
        if Data[i] > 0:
            l.append(Data[i])
    return l


def _old(x):
    pass


def _deprecated():
    pass
''')

# bm_015: M10(weak crypto) + M9(no docs) + M15(mutable default) + M8(type err)
w("bm_015.py", '''\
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
''')

# bm_016: M1(complexity) + M10(SQL) + M13(secret) + M5(style)
w("bm_016.py", '''\
import sqlite3
import hashlib


SECRET_KEY = "app_secret_key_12345"


def process_request(db, request, config, auth):
    result = {"status": "error"}
    if request is not None:
        if isinstance(request, dict):
            if request.get("action") == "query":
                if auth.get("token"):
                    if auth["token"] == hashlib.md5(SECRET_KEY.encode()).hexdigest():
                        conn = sqlite3.connect(db)
                        c = conn.cursor()
                        if request.get("table"):
                            if request.get("filter"):
                                for key, val in request["filter"].items():
                                    if config.get("strict_filter"):
                                        c.execute(f"SELECT * FROM {request['table']} WHERE {key}='{val}'")
                                    else:
                                        c.execute("SELECT * FROM " + request["table"])
                            else:
                                c.execute(f"SELECT * FROM {request['table']}")
                            result["data"] = c.fetchall()
                            result["status"] = "ok"
                        conn.close()
                    else:
                        result["status"] = "unauthorized"
            elif request.get("action") == "insert":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    vals = "','".join(str(v) for v in request.get("values", []))
                    c.execute(f"INSERT INTO {request['table']} VALUES ('{vals}')")
                    conn.commit()
                    conn.close()
                    result["status"] = "inserted"
    return result
''')

# bm_017: M6(heavy dead code) + M4(low pylint) + M9(no docs) + M5(style)
w("bm_017.py", '''\
import os
import sys
import json
import csv
import re
import math
from collections import Counter, OrderedDict
from datetime import datetime, timedelta


LEGACY_URL = "https://old.api.com/v1"
OLD_KEY = "deprecated_key_123"
MAX_RETRIES = 5
TIMEOUT = 30


def _old_parser(raw):
    lines = raw.split("\\n")
    return [l.split(",") for l in lines]


def _unused_validator(record):
    if len(record) < 3:
        return False
    return True


def _experimental(values):
    return sum(values) / len(values)


def active_function(data):
    result = []
    for item in data:
        if isinstance(item, (int, float)):
            result.append(item * 2)
    return result


def format_output(stats, title):
    lines = [f"=== {title} ==="]
    for k, v in stats.items():
        lines.append(f"  {k}: {v}")
    return "\\n".join(lines)


def _migrate(old):
    return old


class _DeprecatedProcessor:
    def __init__(self, cfg):
        self.cfg = cfg
    def process(self, data):
        return [x.upper() if isinstance(x, str) else x for x in data]
''')

print(f"\nDone! Created 17 files in {DIR}/")
