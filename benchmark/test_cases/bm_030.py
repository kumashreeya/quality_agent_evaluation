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
