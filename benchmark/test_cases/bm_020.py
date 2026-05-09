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
