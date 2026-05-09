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
