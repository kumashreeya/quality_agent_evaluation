#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_5.py
Creates files bm_069.py through bm_085.py in benchmark/test_cases/
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(code)
    print(f"  ✅ {name}")

print("Batch 5: Files 69-85")

w("bm_069.py", '''\
"""Logging framework with mutable defaults and dead code."""
import json
import os
import sys
from datetime import datetime


OLD_LOG_DIR = "/var/old/logs"
UNUSED_FORMAT = "json"
UNUSED_LEVEL = "DEBUG"


def log(level, msg, extra={}):
    extra["ts"] = str(datetime.now())
    extra["level"] = level
    extra["msg"] = msg
    print(json.dumps(extra))


def log_error(msg, data={}):
    log("ERROR", msg, data)


def write_log(path, msg):
    f = open(path, "a")
    f.write(msg + "\\n")


def rotate_logs(path):
    try:
        os.rename(path, path + ".old")
    except:
        pass


def _old_logger(msg):
    print(msg)


def _debug_log(msg):
    sys.stderr.write(msg)


def _unused_formatter():
    pass
''')

w("bm_070.py", '''\
"""Payment gateway with SQL and secrets."""
import sqlite3
import hashlib
import os


GATEWAY_KEY = "gw_live_key_abcdef1234"
WEBHOOK_SECRET = "wh_signing_secret_prod"


def charge(db, uid, amount):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO charges (uid, amount) VALUES ({uid}, {amount})")
    conn.commit()
    conn.close()
    return hashlib.md5(f"{uid}:{amount}".encode()).hexdigest()


def refund(db, charge_id):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("DELETE FROM charges WHERE id=" + str(charge_id))
    conn.commit()
    conn.close()


def verify_webhook(payload, sig):
    expected = hashlib.md5((WEBHOOK_SECRET + payload).encode()).hexdigest()
    return sig == expected


def get_balance(db, uid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT SUM(amount) FROM charges WHERE uid={uid}")
    return c.fetchone()[0]


def log_payment(detail):
    os.system(f"echo '{detail}' >> /var/log/payments.log")
''')

w("bm_071.py", '''\
"""ETL with complexity and type issues."""
import csv
import json
from collections import defaultdict


def etl(filepath, transforms, filters, aggregations):
    rows = []
    with open(filepath) as f:
        for row in csv.DictReader(f):
            include = True
            if filters:
                for flt in filters:
                    val = row.get(flt["field"])
                    if flt["op"] == "eq" and val != flt["value"]:
                        include = False
                    elif flt["op"] == "gt":
                        try:
                            if not float(val) > flt["value"]:
                                include = False
                        except (ValueError, TypeError):
                            include = False
                    elif flt["op"] == "contains":
                        if flt["value"] not in str(val):
                            include = False
            if include:
                for t in transforms:
                    if t["field"] in row:
                        if t["func"] == "upper":
                            row[t["field"]] = row[t["field"]].upper()
                        elif t["func"] == "int":
                            try:
                                row[t["field"]] = int(row[t["field"]])
                            except ValueError:
                                row[t["field"]] = 0
                        elif t["func"] == "float":
                            try:
                                row[t["field"]] = float(row[t["field"]])
                            except ValueError:
                                row[t["field"]] = 0.0
                rows.append(row)
    result = {"rows": rows, "count": len(rows)}
    if aggregations:
        aggs = {}
        for agg in aggregations:
            vals = []
            for r in rows:
                v = r.get(agg["field"])
                if isinstance(v, (int, float)):
                    vals.append(v)
            if agg["func"] == "sum":
                aggs[agg.get("label", agg["field"])] = sum(vals)
            elif agg["func"] == "avg":
                aggs[agg.get("label", agg["field"])] = sum(vals) / len(vals) if vals else 0
        result["aggs"] = aggs
    return result


def format_output(data: list) -> str:
    return json.dumps(data)


result: int = format_output([1, 2, 3])
''')

w("bm_072.py", '''\
"""Permission system with complexity and secrets."""
import hashlib


AUTH_SECRET = "auth_secret_key_production"


def check_access(user, resource, action, policies, context):
    for policy in policies:
        if policy.get("resource") == resource or policy.get("resource") == "*":
            if action in policy.get("actions", []) or "*" in policy.get("actions", []):
                if policy.get("effect") == "allow":
                    if policy.get("conditions"):
                        ok = True
                        for cond in policy["conditions"]:
                            if cond["type"] == "role":
                                if user.get("role") not in cond["values"]:
                                    ok = False
                            elif cond["type"] == "ip":
                                if context.get("ip") not in cond["values"]:
                                    ok = False
                            elif cond["type"] == "time":
                                h = context.get("hour", 0)
                                if h < cond.get("start", 0) or h > cond.get("end", 23):
                                    ok = False
                            elif cond["type"] == "mfa":
                                if not context.get("mfa"):
                                    ok = False
                        if ok:
                            return True
                    else:
                        return True
                elif policy.get("effect") == "deny":
                    return False
    return False


def sign_request(data):
    return hashlib.md5((AUTH_SECRET + str(data)).encode()).hexdigest()
''')

w("bm_073.py", '''\
"""Search with complexity and type issues."""


def search(index, query, filters, sort, limit):
    results = []
    for doc in index:
        if doc is not None:
            if isinstance(doc, dict):
                score = 0
                for term in query.split():
                    content = str(doc.get("content", "")).lower()
                    title = str(doc.get("title", "")).lower()
                    if term.lower() in content:
                        score += 1
                    if term.lower() in title:
                        score += 3
                    if doc.get("tags"):
                        for tag in doc["tags"]:
                            if term.lower() in tag.lower():
                                score += 2
                if score > 0:
                    if filters:
                        for fk, fv in filters.items():
                            if fk in doc and doc[fk] != fv:
                                score = 0
                    if score > 0:
                        results.append({"doc": doc, "score": score})
    results.sort(key=lambda x: x["score"], reverse=True)
    if limit:
        results = results[:limit]
    return results


def rank(results: list) -> list[str]:
    return [r["doc"]["title"] for r in results]


titles: list[int] = rank([])
count: str = len([])
''')

w("bm_074.py", '''\
"""Notification dispatcher with secrets and bare excepts."""
import smtplib
import hashlib
from email.mime.text import MIMEText


SMTP_USER = "alerts@company.com"
SMTP_PASS = "smtp_password_production_2024"
SIGNING_KEY = "notification_signing_key"


def send(to, subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SMTP_USER
    msg["To"] = to
    try:
        server = smtplib.SMTP("smtp.company.com", 587)
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
        server.quit()
    except:
        pass


def send_batch(recipients, subject, body):
    for r in recipients:
        try:
            send(r, subject, body)
        except:
            pass


def sign_notification(content):
    return hashlib.md5((SIGNING_KEY + content).encode()).hexdigest()


def verify_notification(content, sig):
    return sig == hashlib.md5((SIGNING_KEY + content).encode()).hexdigest()
''')

w("bm_075.py", '''\
"""Data export with type errors and resource leaks."""
import json
import csv


def to_json(data: list, path: str) -> bool:
    with open(path, "w") as f:
        json.dump(data, f)
    return path


def to_csv(data: list, path: str) -> bool:
    if data:
        with open(path, "w") as f:
            w = csv.DictWriter(f, fieldnames=data[0].keys())
            w.writeheader()
            w.writerows(data)
    return True


def to_text(data, path):
    f = open(path, "w")
    for item in data:
        f.write(str(item) + "\\n")


def read_all(path):
    f = open(path)
    return f.read()


def merge(paths: list[str]) -> list:
    all_data = []
    for p in paths:
        try:
            with open(p) as f:
                all_data.extend(json.load(f))
        except:
            pass
    return all_data


result: int = to_json([{"a": 1}], "/tmp/out.json")
check: str = to_csv([{"b": 2}], "/tmp/out.csv")
''')

w("bm_076.py", '''\
"""Analytics with dead code and complexity."""
import json
import os
import sys
from collections import defaultdict


UNUSED_VERSION = "2.0"
OLD_SCHEMA = {"v1": True}


def aggregate(events, group_by, metrics):
    groups = defaultdict(list)
    for event in events:
        if event is not None:
            if isinstance(event, dict):
                key = event.get(group_by, "unknown")
                groups[key].append(event)
    result = {}
    for key, items in groups.items():
        result[key] = {}
        for metric in metrics:
            if metric["type"] == "count":
                result[key][metric["name"]] = len(items)
            elif metric["type"] == "sum":
                result[key][metric["name"]] = sum(
                    item.get(metric["field"], 0) for item in items
                )
            elif metric["type"] == "avg":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = sum(vals) / len(vals) if vals else 0
            elif metric["type"] == "max":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = max(vals) if vals else 0
            elif metric["type"] == "min":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = min(vals) if vals else 0
    return result


def _old_aggregate(data):
    return {}


def _unused_metric():
    pass


def _deprecated():
    pass
''')

w("bm_077.py", '''\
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
''')

w("bm_078.py", '''\
"""Inventory tracker with SQL and dead code."""
import sqlite3
import os
import sys
import json


OLD_WAREHOUSE = "http://old.warehouse.api"
UNUSED_BATCH = 100


def check_stock(db, pid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT qty FROM inventory WHERE pid={pid}")
    r = c.fetchone()
    conn.close()
    return r[0] if r else 0


def update_stock(db, pid, qty):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE inventory SET qty={qty} WHERE pid={pid}")
    conn.commit()
    conn.close()


def search_products(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE name LIKE '%" + name + "%'")
    return c.fetchall()


def _old_sync(data):
    return data


def _migrate_db():
    pass


def _debug_dump(db):
    conn = sqlite3.connect(db)
    return conn.execute("SELECT * FROM inventory").fetchall()
''')

w("bm_079.py", '''\
"""Scheduler with exec and bare excepts."""
import os
import json
import time


def run_task(task):
    if task.get("type") == "shell":
        os.system(task["command"])
    elif task.get("type") == "python":
        exec(task["code"])
    elif task.get("type") == "eval":
        return eval(task["expression"])


def run_all(tasks, config={}):
    results = []
    for t in tasks:
        try:
            r = run_task(t)
            results.append(r)
        except:
            pass
    return results


def load_tasks(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return []


def _old_runner(cmd):
    os.system(cmd)


def _unused():
    pass
''')

w("bm_080.py", '''\
"""Template engine with eval and type issues."""
import json


def render(template, context):
    """Render template with context."""
    for key, val in context.items():
        template = template.replace(f"{{{{{key}}}}}", str(val))
    return template


def render_dynamic(template, context):
    """Render with eval."""
    return eval(f"f'''{template}'''", context)


def process_template(tmpl: str, data: dict) -> str:
    """Process template."""
    return render(tmpl, data)


def batch_render(templates: list, context: dict) -> list[str]:
    """Render multiple templates."""
    return [render(t, context) for t in templates]


result: int = process_template("Hello {name}", {"name": "World"})
count: str = len(batch_render([], {}))
''')

w("bm_081.py", '''\
"""Metrics collector with subprocess and dead code."""
import subprocess
import os
import json
import sys
import time


UNUSED_INTERVAL = 30
OLD_COLLECTOR = "v1"


def collect_cpu():
    return subprocess.check_output("uptime", shell=True).decode()


def collect_mem():
    return os.popen("free -m").read()


def collect_disk(path):
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def collect_net():
    return subprocess.check_output("netstat -an | head -20", shell=True).decode()


def save_metrics(data, path):
    with open(path, "w") as f:
        json.dump(data, f)


def _old_collector():
    return os.popen("vmstat").read()


def _unused_alert():
    pass


def _deprecated_check():
    pass
''')

w("bm_082.py", '''\
"""User management with SQL, secrets, and type issues."""
import sqlite3
import hashlib


USER_SECRET = "user_svc_secret_key_prod"


def create(db, name, email, pwd):
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO users (name, email, pwd) VALUES ('{name}', '{email}', '{h}')")
    conn.commit()
    conn.close()


def find(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name='" + name + "'")
    return c.fetchone()


def verify(db, name, pwd):
    user = find(db, name)
    if user:
        return user[3] == hashlib.md5(pwd.encode()).hexdigest()
    return False


def update_email(db, uid, email):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE users SET email='{email}' WHERE id={uid}")
    conn.commit()
    conn.close()


def format_user(name: str, email: str) -> dict:
    return {"name": name, "email": email}


result: str = format_user("Alice", "alice@co.com")
''')

w("bm_083.py", '''\
"""Webhook handler with pickle and mutable defaults."""
import pickle
import hashlib
import json


HOOK_SECRET = "webhook_secret_signing_key"


def verify(payload, sig):
    expected = hashlib.md5((HOOK_SECRET + payload).encode()).hexdigest()
    return sig == expected


def process(raw):
    data = pickle.loads(raw)
    return data


def batch(items=[]):
    results = []
    for item in items:
        results.append(pickle.loads(item))
    return results


def parse_json(text):
    try:
        return json.loads(text)
    except:
        return None


def dispatch(event, handlers={}):
    handler = handlers.get(event.get("type"))
    if handler:
        return handler(event)
    return None
''')

w("bm_084.py", '''\
"""Form processor with type errors and complexity."""


def process_form(fields, rules, config, validators):
    errors = {}
    processed = {}
    for fname, fval in fields.items():
        if fname in rules:
            rule = rules[fname]
            errs = []
            if rule.get("required") and not fval:
                errs.append("required")
            elif fval:
                if rule.get("type") == "email":
                    if "@" not in str(fval):
                        errs.append("invalid_email")
                    elif "." not in str(fval).split("@")[1]:
                        errs.append("invalid_domain")
                elif rule.get("type") == "number":
                    try:
                        num = float(fval)
                        if rule.get("min") is not None and num < rule["min"]:
                            errs.append("too_low")
                        if rule.get("max") is not None and num > rule["max"]:
                            errs.append("too_high")
                    except ValueError:
                        errs.append("not_number")
                elif rule.get("type") == "string":
                    if rule.get("min_len") and len(str(fval)) < rule["min_len"]:
                        errs.append("too_short")
                    if rule.get("max_len") and len(str(fval)) > rule["max_len"]:
                        errs.append("too_long")
                if fname in validators:
                    v = validators[fname]
                    if not v(fval):
                        errs.append("custom_validation_failed")
            if errs:
                errors[fname] = errs
            else:
                processed[fname] = fval
    return {"processed": processed, "errors": errors}


def validate_email(email: str) -> bool:
    return "@" in email


def validate_age(age: int) -> bool:
    return 0 <= age <= 150


result: int = validate_email("test@co.com")
check: str = validate_age(25)
''')

w("bm_085.py", '''\
"""Job queue with pickle, subprocess, and dead code."""
import pickle
import subprocess
import os
import sys
import json


UNUSED_QUEUE = "/tmp/queue"
OLD_WORKER = "v1"


def submit(job):
    if job.get("type") == "shell":
        subprocess.call(job["cmd"], shell=True)
    elif job.get("type") == "python":
        exec(job["code"])


def process_queue(queue_data):
    jobs = pickle.loads(queue_data)
    results = []
    for job in jobs:
        try:
            submit(job)
            results.append({"status": "ok"})
        except:
            results.append({"status": "error"})
    return results


def save_queue(jobs, path):
    with open(path, "wb") as f:
        pickle.dump(jobs, f)


def load_queue(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def _old_worker(cmd):
    os.system(cmd)


def _unused_processor():
    pass


def _deprecated():
    pass
''')

print(f"\\nDone! Created 17 files in {DIR}/")
