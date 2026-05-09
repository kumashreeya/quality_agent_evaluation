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
