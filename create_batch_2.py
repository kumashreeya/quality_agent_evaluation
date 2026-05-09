#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_2.py
Creates files bm_018.py through bm_034.py in benchmark/test_cases/
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(code)
    print(f"  ✅ {name}")

print("Batch 2: Files 18-34")

# bm_018: M10(yaml+requests) + M5(style) + M15(mutable default) + M9(no docs)
w("bm_018.py", '''\
import yaml
import requests
import ssl


def load_config(path):
    with open(path) as f:
        return yaml.load(f, Loader=yaml.Loader)


def fetch(url):
    return requests.get(url, verify=False).json()


def post(url, data):
    return requests.post(url, json=data, verify=False)


def download(url, dest):
    r = requests.get(url, verify=False, stream=True)
    with open(dest, "wb") as f:
        for chunk in r.iter_content(1024):
            f.write(chunk)


def create_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def merge_configs(a, b, result={}):
    result.update(a)
    result.update(b)
    return result
''')

# bm_019: M10(SQL+eval) + M13(secrets) + M8(type errors) + M5(style)
w("bm_019.py", '''\
import sqlite3
import hashlib


SECRET = "app_secret_key_12345"
ADMIN_PASS = "admin123!"


def authenticate(db, username, password):
    """Check credentials."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    q = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
    c.execute(q)
    user = c.fetchone()
    conn.close()
    return user


def eval_rule(expr, ctx):
    """Evaluate business rule."""
    return eval(expr, {"ctx": ctx})


def hash_data(data):
    """Hash data."""
    return hashlib.md5(data.encode()).hexdigest()


def check_admin(password):
    return password == ADMIN_PASS


def format_result(name: str, score: int) -> str:
    return f"{name}: {score}"


result: int = format_result("test", 42)
check: str = hash_data(123)
''')

# bm_020: M1(complexity) + M6(dead code) + M9(no docs) + M15(mutable default)
w("bm_020.py", '''\
import json
import os
import sys


OLD_MODE = "legacy"
UNUSED_TIMEOUT = 60


def route_event(event, handlers, middleware, config):
    result = None
    if event is not None:
        if isinstance(event, dict):
            if "type" in event:
                for mw in middleware:
                    if mw.get("enabled"):
                        if mw.get("applies_to") == "*" or event["type"] in mw.get("applies_to", []):
                            if mw.get("action") == "log":
                                pass
                            elif mw.get("action") == "validate":
                                if mw.get("required_fields"):
                                    for field in mw["required_fields"]:
                                        if field not in event:
                                            return {"error": f"missing {field}"}
                            elif mw.get("action") == "transform":
                                if mw.get("transforms"):
                                    for t in mw["transforms"]:
                                        if t["field"] in event:
                                            if t["op"] == "upper":
                                                event[t["field"]] = str(event[t["field"]]).upper()
                handler = handlers.get(event["type"])
                if handler:
                    if config.get("async"):
                        result = {"queued": True, "type": event["type"]}
                    else:
                        result = handler(event)
                else:
                    result = {"error": "no_handler"}
    return result


def collect(item, items=[]):
    items.append(item)
    return items


def _old_router(event):
    return event


def _debug(msg):
    print(msg)
''')

# bm_021: M10(file ops+subprocess) + M8(type errors) + M6(dead) + M4(pylint)
w("bm_021.py", '''\
"""File management service."""
import os
import subprocess
import tempfile


def read_file(filename):
    """Read user file."""
    path = "/var/data/" + filename
    with open(path, "r") as f:
        return f.read()


def compress(src):
    """Compress a directory."""
    subprocess.call(f"tar czf /tmp/out.tar.gz {src}", shell=True)


def list_dir(path):
    """List directory."""
    return subprocess.check_output(f"ls -la {path}", shell=True).decode()


def set_perms(path):
    """Set file permissions."""
    os.system(f"chmod 777 {path}")


def size(path: str) -> int:
    """Get file size."""
    return os.path.getsize(path)


result: str = size("/tmp/test")


def _unused_temp():
    return tempfile.mktemp()


def _old_reader(f):
    return open(f).read()
''')

# bm_022: M13(secrets) + M10(weak crypto+SQL) + M9(no docs) + M5(style)
w("bm_022.py", '''\
import sqlite3
import hashlib
import smtplib
from email.mime.text import MIMEText


SMTP_PASS = "email_s3rvice_p@ss"
API_KEY = "ntfy_key_abcdef1234567890"


def get_recipients(db, group):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT email FROM users WHERE group_name='{group}'")
    results = c.fetchall()
    conn.close()
    return [r[0] for r in results]


def send_email(to, subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = "noreply@example.com"
    msg["To"] = to
    server = smtplib.SMTP("smtp.example.com", 587)
    server.login("noreply@example.com", SMTP_PASS)
    server.send_message(msg)
    server.quit()


def verify_token(token):
    return hashlib.md5(token.encode()).hexdigest()


def log_event(db, uid, msg):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(
        "INSERT INTO events (uid, msg) VALUES ("
        + str(uid) + ", '" + msg + "')"
    )
    conn.commit()
    conn.close()
''')

# bm_023: M1(complexity) + M2(cognitive) + M8(type) + M5(style)
w("bm_023.py", '''\
def calculate_price(items, customer, promos, tax, shipping):
    subtotal = 0
    for item in items:
        price = item["price"] * item["qty"]
        if customer.get("tier") == "gold":
            price *= 0.9
        elif customer.get("tier") == "platinum":
            price *= 0.85
        if item.get("category") in promos:
            promo = promos[item["category"]]
            if promo.get("type") == "percent":
                price *= (1 - promo["value"] / 100)
            elif promo.get("type") == "fixed":
                price -= promo["value"]
                if price < 0:
                    price = 0
            elif promo.get("type") == "bogo":
                if item["qty"] >= 2:
                    free = item["qty"] // 2
                    price = item["price"] * (item["qty"] - free)
        if item.get("clearance"):
            price *= 0.5
        subtotal += price
    if customer.get("coupon"):
        coupon = customer["coupon"]
        if coupon.get("type") == "percent":
            subtotal *= (1 - coupon["value"] / 100)
        elif coupon.get("type") == "fixed":
            subtotal -= coupon["value"]
    if tax.get("enabled"):
        if not customer.get("tax_exempt"):
            subtotal += subtotal * tax.get("rate", 0)
    if shipping.get("free_threshold"):
        if subtotal < shipping["free_threshold"]:
            subtotal += shipping.get("flat_rate", 10)
    return subtotal


def format_price(amount: int) -> str:
    return f"${amount:.2f}"


result: int = format_price(19.99)
''')

# bm_024: M10(all security) + M13(secrets) + M15(bugbear) + M6(dead)
w("bm_024.py", '''\
"""Legacy utility module."""
import os
import pickle
import hashlib
import subprocess
import sqlite3


ROOT_PASS = "r00t_admin_2024"
JWT_KEY = "jwt_key_never_rotate"


def run(cmd):
    """Run shell command."""
    os.system(cmd)


def query(db, sql):
    """Run SQL."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    return c.fetchall()


def deserialize(data):
    """Deserialize bytes."""
    return pickle.loads(data)


def weak_hash(val):
    """Hash with MD5."""
    return hashlib.md5(val.encode()).hexdigest()


def shell(cmd):
    """Shell exec."""
    return subprocess.check_output(cmd, shell=True).decode()


def check_pass(p):
    return p == ROOT_PASS


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def _old_exec(cmd):
    os.system(cmd)
''')

# bm_025: M8(type errors) + M9(no docs) + M6(dead code) + M5(style)
w("bm_025.py", '''\
import os
import sys
import json


UNUSED_X = 42
UNUSED_Y = "hello"


def add(a: int, b: int) -> int:
    return a + b


def multiply(a: float, b: float) -> float:
    return a * b


def concat(a: str, b: str) -> str:
    return a + b


def find_max(nums: list[int]) -> int:
    m = nums[0]
    for n in nums:
        if n > m:
            m = n
    return m


def is_even(n: int) -> bool:
    return n % 2 == 0


x: str = add(1, 2)
y: int = concat("a", "b")
z: bool = multiply("x", "y")
w: float = find_max("abc")


def _old_add(a, b):
    return a + b


def _unused():
    pass
''')

# bm_026: M10(subprocess+file) + M15(bare except via B) + M9(no docs) + M4(low)
w("bm_026.py", '''\
import os
import subprocess
import json


def execute(cmd):
    os.system(cmd)


def check_host(host):
    return subprocess.check_output(f"ping -c 1 {host}", shell=True).decode()


def read_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return {}


def write_log(path, msg):
    f = open(path, "a")
    f.write(msg + "\\n")


def process(items=[]):
    for i in items:
        try:
            items.append(i.upper())
        except:
            pass
    return items


def cleanup(path):
    os.system(f"rm -rf {path}")
''')

# bm_027: M1(complexity) + M10(SQL) + M6(dead) + M9(no docs)
w("bm_027.py", '''\
import sqlite3
import os
import sys


UNUSED_DB = "/old/data.db"


def search(db, criteria, options, limits):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    results = []
    for table in criteria.get("tables", []):
        if table in options.get("allowed_tables", []):
            for field, value in criteria.get("filters", {}).items():
                if options.get("exact_match"):
                    if isinstance(value, str):
                        c.execute(f"SELECT * FROM {table} WHERE {field}='{value}'")
                    elif isinstance(value, int):
                        c.execute(f"SELECT * FROM {table} WHERE {field}={value}")
                    elif isinstance(value, list):
                        for v in value:
                            c.execute(f"SELECT * FROM {table} WHERE {field}='{v}'")
                            results.extend(c.fetchall())
                else:
                    if isinstance(value, str):
                        c.execute(f"SELECT * FROM {table} WHERE {field} LIKE '%{value}%'")
                results.extend(c.fetchall())
            if limits.get("max_results"):
                results = results[:limits["max_results"]]
    conn.close()
    return results


def _old_search(db, q):
    return []


def _migrate():
    pass
''')

# bm_028: M13(secrets) + M8(type) + M15(mutable default) + M5(style)
w("bm_028.py", '''\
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
''')

# bm_029: M10(pickle+exec) + M6(dead) + M4(pylint low) + M8(type)
w("bm_029.py", '''\
"""Plugin execution engine."""
import pickle
import json
import os
import sys


PLUGIN_DIR = "/var/plugins"
UNUSED_VERSION = "1.0"


def load_plugin(path):
    """Load plugin from pickle."""
    with open(path, "rb") as f:
        return pickle.load(f)


def run_plugin(code):
    """Execute plugin code."""
    exec(code)


def eval_expr(expr):
    """Evaluate expression."""
    return eval(expr)


def process_msg(raw):
    """Process message."""
    msg = pickle.loads(raw)
    if msg.get("action") == "exec":
        exec(msg["code"])
    return msg


def safe_load(text: str) -> dict:
    """Load JSON."""
    return json.loads(text)


result: int = safe_load('{"a": 1}')


def _old_loader(p):
    return pickle.load(open(p, "rb"))


def _debug():
    pass
''')

# bm_030: M1(complexity) + M5(style) + M9(no docs) + M6(dead)
w("bm_030.py", '''\
import json
import os
import sys


UNUSED_A = True
UNUSED_B = 999


def build_response(request, data, templates, config, auth):
    response = {"status": 200, "body": None}
    if request is not None:
        if isinstance(request, dict):
            if request.get("method") == "GET":
                if auth.get("valid"):
                    template = templates.get(request.get("path"))
                    if template:
                        if template.get("type") == "json":
                            if config.get("compress"):
                                response["body"] = json.dumps(data)
                                response["headers"] = {"Content-Encoding": "gzip"}
                            else:
                                response["body"] = json.dumps(data, indent=2)
                        elif template.get("type") == "html":
                            if template.get("layout"):
                                response["body"] = template["layout"].format(content=str(data))
                            else:
                                response["body"] = f"<html><body>{data}</body></html>"
                    else:
                        response["status"] = 404
                        response["body"] = "Not Found"
                else:
                    response["status"] = 401
            elif request.get("method") == "POST":
                if auth.get("role") == "admin":
                    if request.get("body"):
                        response["body"] = {"saved": True}
                    else:
                        response["status"] = 400
                else:
                    response["status"] = 403
    return response


def _old_handler(req):
    return {}


def _debug_resp(r):
    print(r)
''')

# bm_031: M10(SQL+cmd) + M13(secret) + M9(no docs) + M15(bugbear)
w("bm_031.py", '''\
import os
import sqlite3
import hashlib


ADMIN_TOKEN = "admin_token_secret_value_123"


def run_maintenance(cmd):
    os.system(cmd)


def get_user(db, uid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE id={uid}")
    return c.fetchone()


def update_user(db, uid, field, value):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE users SET {field}='{value}' WHERE id={uid}")
    conn.commit()
    conn.close()


def verify_admin(token):
    return hashlib.md5(token.encode()).hexdigest() == hashlib.md5(ADMIN_TOKEN.encode()).hexdigest()


def batch_update(db, updates=[]):
    conn = sqlite3.connect(db)
    for u in updates:
        conn.execute(f"UPDATE {u['table']} SET {u['field']}='{u['value']}' WHERE id={u['id']}")
    conn.commit()
    conn.close()
''')

# bm_032: M8(type) + M6(dead) + M5(style) + M15(mutable+bare except)
w("bm_032.py", '''\
import json
import os
import sys


UNUSED_MODE = "debug"


def parse(text: str) -> dict:
    return json.loads(text)


def stringify(data: dict) -> str:
    return json.dumps(data)


def merge(a: dict, b: dict, result={}) -> dict:
    result.update(a)
    result.update(b)
    return result


def safe_int(val):
    try:
        return int(val)
    except:
        return None


def safe_float(val):
    try:
        return float(val)
    except:
        return None


x: int = parse('{"a": 1}')
y: dict = stringify({"b": 2})
z: str = safe_int("hello")


def _old_parse(t):
    return eval(t)


def _unused():
    pass
''')

# bm_033: M1(complexity) + M10(SQL) + M8(type) + M6(dead)
w("bm_033.py", '''\
import sqlite3
import os
import sys


UNUSED_CONN = None


def process_records(db, records, rules, output_config):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    processed = []
    for record in records:
        if record is not None:
            if isinstance(record, dict):
                if record.get("id"):
                    for rule in rules:
                        if rule.get("field") in record:
                            val = record[rule["field"]]
                            if rule.get("op") == "validate":
                                if rule.get("type") == "range":
                                    if isinstance(val, (int, float)):
                                        if val < rule.get("min", 0):
                                            record["_error"] = "below_min"
                                        elif val > rule.get("max", 9999):
                                            record["_error"] = "above_max"
                                elif rule.get("type") == "lookup":
                                    c.execute(f"SELECT * FROM {rule['table']} WHERE id='{val}'")
                                    if not c.fetchone():
                                        record["_error"] = "not_found"
                            elif rule.get("op") == "transform":
                                if isinstance(val, str):
                                    if rule.get("func") == "upper":
                                        record[rule["field"]] = val.upper()
                                    elif rule.get("func") == "trim":
                                        record[rule["field"]] = val.strip()
                    if "_error" not in record:
                        processed.append(record)
    conn.close()
    return processed


def format_output(data: list) -> str:
    return str(data)


result: int = format_output([1, 2, 3])


def _old_process(records):
    return records
''')

# bm_034: M10(mixed security) + M5(style) + M15(bugbear) + M6(dead)
w("bm_034.py", '''\
import os;import pickle;import hashlib;import subprocess


def run(cmd):
    os.system(cmd)


def shell(cmd):
    return subprocess.check_output(cmd, shell=True).decode()


def load(data):
    return pickle.loads(data)


def hash(val):
    return hashlib.md5(val.encode()).hexdigest()


def exec_code(code):
    exec(code)


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def safe(fn):
    try:
        return fn()
    except:
        pass


def _old(x):
    return x


def _unused():
    pass
''')

print(f"\nDone! Created 17 files in {DIR}/")
