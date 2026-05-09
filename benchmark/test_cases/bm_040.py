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
    return response
