#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_3.py
Creates files bm_035.py through bm_051.py in benchmark/test_cases/
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(code)
    print(f"  ✅ {name}")

print("Batch 3: Files 35-51")

# bm_035: M7(duplication) + M5(style) + M9(no docs) + M4(pylint)
w("bm_035.py", '''\
def process_q1(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\\n".join(lines)


def process_q2(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\\n".join(lines)


def process_q3(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\\n".join(lines)


def process_q4(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\\n".join(lines)
''')

# bm_036: M7(duplication) + M10(SQL) + M6(dead) + M5(style)
w("bm_036.py", '''\
"""Report module with duplicated SQL patterns."""
import sqlite3
import os


UNUSED_DB = "/old/db.sqlite"


def get_active_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='active'")
    results = c.fetchall()
    conn.close()
    return results


def get_inactive_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='inactive'")
    results = c.fetchall()
    conn.close()
    return results


def get_pending_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='pending'")
    results = c.fetchall()
    conn.close()
    return results


def get_banned_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='banned'")
    results = c.fetchall()
    conn.close()
    return results


def search_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name LIKE '%" + name + "%'")
    return c.fetchall()


def _old_getter(db):
    pass
''')

# bm_037: M1(CC) + M8(type) + M13(secret) + M15(mutable default)
w("bm_037.py", '''\
"""Config resolver with complexity and type issues."""
import hashlib


CONFIG_SECRET = "cfg_secret_key_production"


def resolve(base, overrides, user_prefs, flags, defaults):
    """Resolve configuration with deep merging."""
    final = {}
    for key in defaults:
        value = defaults[key]
        if key in base:
            value = base[key]
            if isinstance(value, dict):
                if key in overrides:
                    if isinstance(overrides[key], dict):
                        for sk, sv in overrides[key].items():
                            if sk in value:
                                if isinstance(sv, type(value[sk])):
                                    value[sk] = sv
                                else:
                                    if flags.get("strict"):
                                        raise TypeError(f"Mismatch: {key}.{sk}")
                            else:
                                if flags.get("allow_new"):
                                    value[sk] = sv
                if key in user_prefs:
                    if isinstance(user_prefs[key], dict):
                        if flags.get("user_override"):
                            for pk, pv in user_prefs[key].items():
                                if pk in value:
                                    value[pk] = pv
            else:
                if key in overrides:
                    value = overrides[key]
                if key in user_prefs:
                    if flags.get("user_override"):
                        value = user_prefs[key]
        final[key] = value
    return final


def sign_config(data):
    return hashlib.md5((CONFIG_SECRET + str(data)).encode()).hexdigest()


def merge(a, b, result={}):
    result.update(a)
    result.update(b)
    return result


def format_key(key: int) -> str:
    return f"key_{key}"


x: int = format_key(42)
''')

# bm_038: M10(subprocess+pickle) + M6(dead) + M9(no docs) + M5(style)
w("bm_038.py", '''\
import subprocess
import pickle
import os
import sys
import json


OLD_SCRIPT = "/var/old/run.sh"
UNUSED_PID = None


def run_job(cmd):
    subprocess.call(cmd, shell=True)


def check_service(name):
    return subprocess.check_output(f"systemctl status {name}", shell=True).decode()


def save_state(state, path):
    with open(path, "wb") as f:
        pickle.dump(state, f)


def load_state(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def schedule(cmd, delay):
    os.system(f"sleep {delay} && {cmd} &")


def _old_runner(script):
    os.system(f"bash {script}")


def _unused_check():
    return os.popen("uptime").read()


def _deprecated_save(data):
    pass
''')

# bm_039: M8(type) + M15(bare except) + M6(dead) + M9(no docs)
w("bm_039.py", '''\
import json
import os
import sys


UNUSED_MODE = "test"


def parse(text: str) -> dict:
    try:
        return json.loads(text)
    except:
        return None


def stringify(data: dict) -> str:
    return json.dumps(data)


def read(path: str) -> str:
    try:
        with open(path) as f:
            return f.read()
    except:
        return ""


def convert(val: str) -> int:
    try:
        return int(val)
    except:
        return None


def process(items: list[str]) -> list[int]:
    return items


x: dict = stringify({"a": 1})
y: int = parse("hello")
z: str = convert("42")


def _old_parse(t):
    return eval(t)


def _unused():
    pass
''')

# bm_040: M10(SQL+cmd) + M1(complexity) + M5(style) + M13(secret)
w("bm_040.py", '''\
import sqlite3
import os


ADMIN_KEY = "admin_api_key_secret_12345"


def handle_request(db, request, auth, config):
    response = {"code": 500}
    if request is not None:
        if isinstance(request, dict):
            if auth.get("key") == ADMIN_KEY:
                if request.get("action") == "query":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("table"):
                        if request.get("where"):
                            for k, v in request["where"].items():
                                c.execute(f"SELECT * FROM {request['table']} WHERE {k}='{v}'")
                        else:
                            c.execute(f"SELECT * FROM {request['table']}")
                        response["data"] = c.fetchall()
                        response["code"] = 200
                    conn.close()
                elif request.get("action") == "exec":
                    os.system(request.get("command", ""))
                    response["code"] = 200
                elif request.get("action") == "delete":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    c.execute("DELETE FROM " + request["table"] + " WHERE id=" + str(request["id"]))
                    conn.commit()
                    conn.close()
                    response["code"] = 200
            else:
                response["code"] = 401
    return response
''')

# bm_041: M7(duplication) + M8(type) + M9(no docs) + M6(dead)
w("bm_041.py", '''\
import os


UNUSED_FLAG = True


def validate_name(name):
    if name is None:
        return False, "Name is required"
    if not isinstance(name, str):
        return False, "Name must be a string"
    if len(name) < 2:
        return False, "Name too short"
    if len(name) > 100:
        return False, "Name too long"
    return True, "OK"


def validate_email(email):
    if email is None:
        return False, "Email is required"
    if not isinstance(email, str):
        return False, "Email must be a string"
    if len(email) < 2:
        return False, "Email too short"
    if len(email) > 100:
        return False, "Email too long"
    if "@" not in email:
        return False, "Invalid email"
    return True, "OK"


def validate_phone(phone):
    if phone is None:
        return False, "Phone is required"
    if not isinstance(phone, str):
        return False, "Phone must be a string"
    if len(phone) < 2:
        return False, "Phone too short"
    if len(phone) > 100:
        return False, "Phone too long"
    return True, "OK"


def validate_address(address):
    if address is None:
        return False, "Address is required"
    if not isinstance(address, str):
        return False, "Address must be a string"
    if len(address) < 2:
        return False, "Address too short"
    if len(address) > 100:
        return False, "Address too long"
    return True, "OK"


def format_result(valid: bool, msg: str) -> int:
    return f"{valid}: {msg}"


x: int = format_result(True, "OK")
''')

# bm_042: M10(weak crypto+SQL) + M15(mutable) + M5(style) + M6(dead)
w("bm_042.py", '''\
import hashlib
import sqlite3
import os


UNUSED_SALT = "old_salt"


def auth(db, user, pwd):
    """Authenticate user."""
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{user}' AND pass='{h}'")
    result = c.fetchone()
    conn.close()
    return result is not None


def reset_token(email):
    """Generate reset token."""
    return hashlib.sha1(email.encode()).hexdigest()


def sign(data):
    """Sign data."""
    return hashlib.md5(data.encode()).hexdigest()


def cache(key, val, store={}):
    """Cache with mutable default."""
    store[key] = val
    return store


def _old_auth(u, p):
    return hashlib.md5(p.encode()).hexdigest()


def _unused():
    pass
''')

# bm_043: M1(complexity) + M6(dead) + M8(type) + M9(no docs)
w("bm_043.py", '''\
import json
import os
import sys


UNUSED_X = "old"
UNUSED_Y = 42


def build_report(data, config, templates, auth, output):
    sections = []
    for item in data:
        if item is not None:
            if isinstance(item, dict):
                if config.get("include"):
                    if item.get("status") == "active":
                        if item.get("score", 0) > config.get("min_score", 0):
                            if auth.get("role") in config.get("allowed_roles", []):
                                template = templates.get(item.get("type"))
                                if template:
                                    if template.get("format") == "json":
                                        sections.append(json.dumps(item))
                                    elif template.get("format") == "text":
                                        sections.append(str(item))
                                    else:
                                        sections.append(repr(item))
                                else:
                                    sections.append(str(item))
    if output.get("type") == "file":
        with open(output["path"], "w") as f:
            f.write("\\n".join(sections))
    return sections


def format_section(data: list) -> str:
    return str(data)


result: int = format_section([1, 2])


def _old_builder(data):
    return str(data)


def _unused():
    pass
''')

# bm_044: M10(all security patterns) + M13(secret) + M5(style) + M15(bugbear)
w("bm_044.py", '''\
import os;import pickle;import subprocess;import sqlite3;import hashlib

SECRET = "master_key_production_2024"


def cmd(c):
    os.system(c)


def shell(c):
    return subprocess.check_output(c, shell=True).decode()


def sql(db, q):
    conn = sqlite3.connect(db)
    return conn.execute(q).fetchall()


def load(d):
    return pickle.loads(d)


def hash(v):
    return hashlib.md5(v.encode()).hexdigest()


def run(code):
    exec(code)


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def find(db, name):
    conn = sqlite3.connect(db)
    conn.execute(f"SELECT * FROM t WHERE n='{name}'")
    return conn.fetchall()
''')

# bm_045: M8(type errors) + M9(no docs) + M6(dead) + M15(mutable default)
w("bm_045.py", '''\
import math
import os
import sys


UNUSED_PI = 3.14
UNUSED_E = 2.71


def area_circle(r: float) -> float:
    return math.pi * r ** 2


def area_rect(w: float, h: float) -> float:
    return w * h


def volume_sphere(r: float) -> float:
    return (4/3) * math.pi * r ** 3


def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)


def accumulate(val, total=[0]):
    total[0] += val
    return total[0]


a: str = area_circle(5)
b: int = area_rect("wide", "tall")
c: bool = volume_sphere("big")
d: str = distance(0, 0, 3, 4)


def _old_area(r):
    return 3.14 * r * r


def _unused_vol(r):
    return (4/3) * 3.14 * r ** 3
''')

# bm_046: M10(SQL+file) + M1(CC) + M6(dead) + M4(pylint low)
w("bm_046.py", '''\
"""Inventory system with complexity."""
import sqlite3
import os
import sys


OLD_DB = "/old/inventory.db"
UNUSED_LIMIT = 1000


def manage_inventory(db, action, params, auth, config):
    """Manage inventory."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    result = {"status": "error"}
    if auth.get("valid"):
        if action == "check":
            if params.get("product_id"):
                c.execute(f"SELECT qty FROM inventory WHERE pid={params['product_id']}")
                row = c.fetchone()
                if row:
                    if row[0] > config.get("low_threshold", 10):
                        result = {"status": "ok", "qty": row[0], "level": "normal"}
                    elif row[0] > 0:
                        result = {"status": "ok", "qty": row[0], "level": "low"}
                    else:
                        result = {"status": "ok", "qty": 0, "level": "out"}
                else:
                    result = {"status": "not_found"}
        elif action == "update":
            if auth.get("role") == "admin":
                c.execute(f"UPDATE inventory SET qty={params['qty']} WHERE pid={params['product_id']}")
                conn.commit()
                result = {"status": "updated"}
        elif action == "search":
            name = params.get("name", "")
            c.execute("SELECT * FROM products WHERE name LIKE '%" + name + "%'")
            result = {"status": "ok", "results": c.fetchall()}
        elif action == "delete":
            if auth.get("role") == "admin":
                c.execute("DELETE FROM inventory WHERE pid=" + str(params["product_id"]))
                conn.commit()
                result = {"status": "deleted"}
    else:
        result = {"status": "unauthorized"}
    conn.close()
    return result


def _old_check(db, pid):
    return None


def _migrate():
    pass
''')

# bm_047: M13(secrets) + M8(type) + M15(mutable) + M5(style)
w("bm_047.py", '''\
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
''')

# bm_048: M1(CC) + M2(cognitive) + M6(dead) + M5(style)
w("bm_048.py", '''\
import json
import os
import sys


UNUSED_A = True


def process_events(events, routes, transforms, sinks):
    processed = []
    dropped = []
    for event in events:
        if event is not None:
            if isinstance(event, dict):
                if "type" in event:
                    matched = None
                    for route in routes:
                        if route.get("type") == event["type"]:
                            if route.get("conditions"):
                                ok = True
                                for c in route["conditions"]:
                                    if c["op"] == "eq":
                                        if event.get(c["field"]) != c["value"]:
                                            ok = False
                                    elif c["op"] == "gt":
                                        if not event.get(c["field"], 0) > c["value"]:
                                            ok = False
                                    elif c["op"] == "exists":
                                        if c["field"] not in event:
                                            ok = False
                                if ok:
                                    matched = route
                                    break
                            else:
                                matched = route
                                break
                    if matched:
                        if matched.get("transform"):
                            t = transforms.get(matched["transform"])
                            if t:
                                for step in t:
                                    if step["action"] == "add":
                                        event[step["field"]] = step["value"]
                                    elif step["action"] == "remove":
                                        event.pop(step["field"], None)
                                    elif step["action"] == "rename":
                                        if step["from"] in event:
                                            event[step["to"]] = event.pop(step["from"])
                        processed.append(event)
                    else:
                        dropped.append(event)
    return {"processed": processed, "dropped": dropped}


def _old_processor(events):
    return events
''')

# bm_049: M10(pickle+eval) + M8(type) + M9(no docs) + M6(dead)
w("bm_049.py", '''\
import pickle
import json
import os


UNUSED_PATH = "/tmp/old"


def deserialize(data):
    return pickle.loads(data)


def evaluate(expr):
    return eval(expr)


def execute(code):
    exec(code)


def safe_json(text):
    try:
        return json.loads(text)
    except:
        return None


def transform(val: str) -> int:
    return val.upper()


def convert(x: int) -> str:
    return x + 1


a: int = transform("hello")
b: str = convert(42)


def _old_load(p):
    return pickle.load(open(p, "rb"))


def _unused():
    pass
''')

# bm_050: M7(duplication) + M10(SQL) + M13(secret) + M5(style)
w("bm_050.py", '''\
import sqlite3
import hashlib

DB_SECRET = "db_signing_key_prod"


def count_orders_jan(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='jan'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_feb(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='feb'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_mar(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='mar'")
    result = c.fetchone()[0]
    conn.close()
    return result


def count_orders_apr(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE month='apr'")
    result = c.fetchone()[0]
    conn.close()
    return result


def sign(data):
    return hashlib.md5((DB_SECRET + data).encode()).hexdigest()
''')

# bm_051: M1(CC) + M8(type) + M15(mutable) + M6(dead)
w("bm_051.py", '''\
import json
import os


UNUSED_CFG = {}


def walk_tree(node, visitors, depth, max_depth, opts):
    results = []
    if node is None:
        return results
    if depth > max_depth:
        if opts.get("on_max") == "error":
            raise RecursionError("Too deep")
        elif opts.get("on_max") == "skip":
            return results
    ntype = node.get("type", "unknown")
    for v in visitors:
        if v.get("handles") == ntype or v.get("handles") == "*":
            if v.get("pre"):
                action = v.get("action", "collect")
                if action == "collect":
                    results.append({"id": node.get("id"), "type": ntype, "depth": depth})
                elif action == "transform":
                    if v.get("field") in node:
                        if v.get("op") == "upper":
                            node[v["field"]] = str(node[v["field"]]).upper()
                elif action == "filter":
                    if v.get("cond"):
                        c = v["cond"]
                        if c.get("op") == "eq":
                            if node.get(c["field"]) != c["value"]:
                                return results
    children = node.get("children", [])
    for child in children:
        results.extend(walk_tree(child, visitors, depth + 1, max_depth, opts))
    return results


def collect(item, items=[]):
    items.append(item)
    return items


def format_tree(tree: list) -> str:
    return str(tree)


x: int = format_tree([1, 2])


def _old_walker(node):
    return []
''')

print(f"\\nDone! Created 17 files in {DIR}/")
