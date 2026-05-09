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
            f.write("\n".join(sections))
    return sections


def format_section(data: list) -> str:
    return str(data)


result: int = format_section([1, 2])


def _old_builder(data):
    return str(data)


def _unused():
    pass
