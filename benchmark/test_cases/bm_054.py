import pickle
import json


def process_batch(items, rules, config, output):
    results = {"ok": [], "err": [], "skip": []}
    for item in items:
        if item is not None:
            if isinstance(item, dict):
                if item.get("id"):
                    valid = True
                    for rule in rules:
                        if rule["field"] in item:
                            val = item[rule["field"]]
                            if rule["op"] == "gt":
                                if not val > rule["val"]:
                                    valid = False
                            elif rule["op"] == "lt":
                                if not val < rule["val"]:
                                    valid = False
                            elif rule["op"] == "eq":
                                if val != rule["val"]:
                                    valid = False
                            elif rule["op"] == "in":
                                if val not in rule["val"]:
                                    valid = False
                    if valid:
                        if config.get("transform"):
                            for t in config["transform"]:
                                if t["field"] in item:
                                    if t["func"] == "upper":
                                        item[t["field"]] = str(item[t["field"]]).upper()
                                    elif t["func"] == "round":
                                        if isinstance(item[t["field"]], float):
                                            item[t["field"]] = round(item[t["field"]], 2)
                        results["ok"].append(item)
                    else:
                        results["err"].append(item)
            else:
                results["skip"].append(str(item))
    return results


def serialize(data):
    return pickle.dumps(data)


def deserialize(raw):
    return pickle.loads(raw)
