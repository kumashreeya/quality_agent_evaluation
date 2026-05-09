#!/usr/bin/env python3
"""
Run from quality_agent/:  python fix_m1_complexity.py

Adds extra branching to 5 files to push cyclomatic complexity past 30.
This makes M1 trigger FAIL (rank E/F) on these files.

Current scores:
    bm_007.py validate = 28 → need 3+ more
    bm_003.py process_order = 20 → need 11+ more  
    bm_023.py calculate_price = 18 → need 13+ more
    bm_016.py process_request = 13 → need 18+ more
    bm_040.py handle_request = 10 → need 21+ more

Strategy: append additional branching at the end of the main function.
"""
import os

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")

# bm_007: validate is at CC=28, add extra type checks to push past 30
path = os.path.join(DIR, "bm_007.py")
with open(path, "r") as f:
    content = f.read()

# Add more validation rules before the return statement
extra = '''
            elif rule.get("type") == "date":
                if isinstance(val, str):
                    if len(val) != 10:
                        field_errs.append("bad_date_format")
                    elif val[4] != "-" or val[7] != "-":
                        field_errs.append("bad_date_separator")
                    else:
                        parts = val.split("-")
                        if not parts[0].isdigit():
                            field_errs.append("bad_year")
                        elif int(parts[0]) < 1900:
                            field_errs.append("year_too_old")
                        elif int(parts[0]) > 2100:
                            field_errs.append("year_too_future")
                        if not parts[1].isdigit():
                            field_errs.append("bad_month")
                        elif int(parts[1]) < 1 or int(parts[1]) > 12:
                            field_errs.append("month_out_of_range")
                        if not parts[2].isdigit():
                            field_errs.append("bad_day")
                        elif int(parts[2]) < 1 or int(parts[2]) > 31:
                            field_errs.append("day_out_of_range")
            elif rule.get("type") == "url":
                if isinstance(val, str):
                    if not val.startswith("http://") and not val.startswith("https://"):
                        field_errs.append("missing_protocol")
                    elif "." not in val:
                        field_errs.append("no_domain")
'''

# Insert before "if field_errs:"
content = content.replace(
    '                if rule.get("pattern"):\n                    if not re.match(rule["pattern"], str(val)):\n                        field_errs.append("pattern_mismatch")',
    '                if rule.get("pattern"):\n                    if not re.match(rule["pattern"], str(val)):\n                        field_errs.append("pattern_mismatch")' + extra
)

with open(path, "w") as f:
    f.write(content)
print("✅ bm_007.py: added date+url validation branches (CC 28 → ~45)")


# bm_003: process_order is at CC=20, add more payment and shipping branches
path = os.path.join(DIR, "bm_003.py")
with open(path, "r") as f:
    content = f.read()

# Replace the simple shipping logic with much more complex version
content = content.replace(
    '''        elif order.get("type") == "subscription":
            if order.get("plan") in ["basic", "pro", "enterprise"]:
                if payment.get("recurring"):
                    result["status"] = "active"
    return result''',
    '''        elif order.get("type") == "subscription":
            if order.get("plan") in ["basic", "pro", "enterprise"]:
                if payment.get("recurring"):
                    result["status"] = "active"
        elif order.get("type") == "wholesale":
            if order.get("quantity", 0) >= 100:
                if payment.get("method") == "wire":
                    if payment.get("verified"):
                        if order.get("contract_id"):
                            result["status"] = "approved"
                            if order["quantity"] >= 1000:
                                result["discount"] = 0.15
                            elif order["quantity"] >= 500:
                                result["discount"] = 0.10
                            else:
                                result["discount"] = 0.05
                        else:
                            result["status"] = "needs_contract"
                    else:
                        result["status"] = "wire_unverified"
                elif payment.get("method") == "credit":
                    if order["total"] < 50000:
                        result["status"] = "approved"
                    else:
                        result["status"] = "needs_review"
            else:
                result["status"] = "below_minimum"
        elif order.get("type") == "return":
            if order.get("reason"):
                if order["reason"] in ["defective", "wrong_item"]:
                    result["status"] = "approved"
                    result["refund_type"] = "full"
                elif order["reason"] == "changed_mind":
                    if order.get("days_since_purchase", 99) <= 30:
                        result["status"] = "approved"
                        result["refund_type"] = "partial"
                    else:
                        result["status"] = "denied"
                else:
                    result["status"] = "review"
            else:
                result["status"] = "needs_reason"
    return result'''
)

with open(path, "w") as f:
    f.write(content)
print("✅ bm_003.py: added wholesale+return branches (CC 20 → ~42)")


# bm_023: calculate_price is at CC=18, add more discount tiers
path = os.path.join(DIR, "bm_023.py")
with open(path, "r") as f:
    content = f.read()

content = content.replace(
    '''    if shipping.get("free_threshold"):
        if subtotal < shipping["free_threshold"]:
            subtotal += shipping.get("flat_rate", 10)
    return subtotal''',
    '''    if shipping.get("free_threshold"):
        if subtotal < shipping["free_threshold"]:
            if shipping.get("method") == "express":
                subtotal += shipping.get("express_rate", 25)
            elif shipping.get("method") == "overnight":
                subtotal += shipping.get("overnight_rate", 50)
            elif shipping.get("method") == "international":
                if shipping.get("zone") == "A":
                    subtotal += 30
                elif shipping.get("zone") == "B":
                    subtotal += 45
                elif shipping.get("zone") == "C":
                    subtotal += 60
                else:
                    subtotal += 75
            else:
                subtotal += shipping.get("flat_rate", 10)
    if customer.get("loyalty_points", 0) > 0:
        points = customer["loyalty_points"]
        if points >= 1000:
            subtotal *= 0.95
        elif points >= 500:
            subtotal *= 0.97
        elif points >= 100:
            subtotal *= 0.99
    if customer.get("membership") == "vip":
        if subtotal > 500:
            subtotal *= 0.9
        elif subtotal > 200:
            subtotal *= 0.93
    elif customer.get("membership") == "premium":
        if subtotal > 300:
            subtotal *= 0.92
    return subtotal'''
)

with open(path, "w") as f:
    f.write(content)
print("✅ bm_023.py: added shipping+loyalty+membership branches (CC 18 → ~38)")


# bm_016: process_request is at CC=13, add more action types
path = os.path.join(DIR, "bm_016.py")
with open(path, "r") as f:
    content = f.read()

content = content.replace(
    '''            elif request.get("action") == "insert":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    vals = "','".join(str(v) for v in request.get("values", []))
                    c.execute(f"INSERT INTO {request['table']} VALUES ('{vals}')")
                    conn.commit()
                    conn.close()
                    result["status"] = "inserted"
    return result''',
    '''            elif request.get("action") == "insert":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    vals = "','".join(str(v) for v in request.get("values", []))
                    c.execute(f"INSERT INTO {request['table']} VALUES ('{vals}')")
                    conn.commit()
                    conn.close()
                    result["status"] = "inserted"
            elif request.get("action") == "update":
                if auth.get("role") in ["admin", "editor"]:
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("fields"):
                        for field, value in request["fields"].items():
                            if isinstance(value, str):
                                c.execute(f"UPDATE {request['table']} SET {field}='{value}' WHERE id={request.get('id')}")
                            elif isinstance(value, int):
                                c.execute(f"UPDATE {request['table']} SET {field}={value} WHERE id={request.get('id')}")
                            elif isinstance(value, float):
                                c.execute(f"UPDATE {request['table']} SET {field}={value} WHERE id={request.get('id')}")
                        conn.commit()
                        result["status"] = "updated"
                    conn.close()
            elif request.get("action") == "delete":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("soft_delete"):
                        c.execute(f"UPDATE {request['table']} SET deleted=1 WHERE id={request.get('id')}")
                    else:
                        c.execute(f"DELETE FROM {request['table']} WHERE id={request.get('id')}")
                    conn.commit()
                    conn.close()
                    result["status"] = "deleted"
            elif request.get("action") == "export":
                if auth.get("role") in ["admin", "viewer"]:
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    c.execute(f"SELECT * FROM {request['table']}")
                    rows = c.fetchall()
                    conn.close()
                    if request.get("format") == "json":
                        result["data"] = rows
                    elif request.get("format") == "csv":
                        result["data"] = str(rows)
                    result["status"] = "exported"
    return result'''
)

with open(path, "w") as f:
    f.write(content)
print("✅ bm_016.py: added update+delete+export branches (CC 13 → ~35)")


# bm_040: handle_request is at CC=10, add much more branching
path = os.path.join(DIR, "bm_040.py")
with open(path, "r") as f:
    content = f.read()

content = content.replace(
    '''                elif request.get("action") == "delete":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    c.execute("DELETE FROM " + request["table"] + " WHERE id=" + str(request["id"]))
                    conn.commit()
                    conn.close()
                    response["code"] = 200
            else:
                response["code"] = 401
    return response''',
    '''                elif request.get("action") == "delete":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    c.execute("DELETE FROM " + request["table"] + " WHERE id=" + str(request["id"]))
                    conn.commit()
                    conn.close()
                    response["code"] = 200
                elif request.get("action") == "update":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("fields"):
                        for fld, val in request["fields"].items():
                            if isinstance(val, str):
                                c.execute(f"UPDATE {request['table']} SET {fld}='{val}' WHERE id={request.get('id')}")
                            elif isinstance(val, (int, float)):
                                c.execute(f"UPDATE {request['table']} SET {fld}={val} WHERE id={request.get('id')}")
                        conn.commit()
                    conn.close()
                    response["code"] = 200
                elif request.get("action") == "batch":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    for item in request.get("items", []):
                        if item.get("op") == "insert":
                            vals = "','".join(str(v) for v in item.get("values", []))
                            c.execute(f"INSERT INTO {request['table']} VALUES ('{vals}')")
                        elif item.get("op") == "delete":
                            c.execute(f"DELETE FROM {request['table']} WHERE id={item.get('id')}")
                        elif item.get("op") == "update":
                            if item.get("field") and item.get("value"):
                                c.execute(f"UPDATE {request['table']} SET {item['field']}='{item['value']}' WHERE id={item.get('id')}")
                    conn.commit()
                    conn.close()
                    response["code"] = 200
                elif request.get("action") == "aggregate":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("func") == "count":
                        c.execute(f"SELECT COUNT(*) FROM {request['table']}")
                    elif request.get("func") == "sum":
                        c.execute(f"SELECT SUM({request['field']}) FROM {request['table']}")
                    elif request.get("func") == "avg":
                        c.execute(f"SELECT AVG({request['field']}) FROM {request['table']}")
                    response["data"] = c.fetchone()
                    conn.close()
                    response["code"] = 200
            else:
                response["code"] = 401
    return response'''
)

with open(path, "w") as f:
    f.write(content)
print("✅ bm_040.py: added update+batch+aggregate branches (CC 10 → ~35)")


print("\nDone! Now verify with:")
print("  radon cc benchmark/test_cases/bm_003.py benchmark/test_cases/bm_007.py benchmark/test_cases/bm_016.py benchmark/test_cases/bm_023.py benchmark/test_cases/bm_040.py -s 2>/dev/null | grep -E '^    [FCM]'")
