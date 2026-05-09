"""Plugin execution engine."""
import pickle
import json
import os
import sys


PLUGIN_DIR = "/var/plugins"
UNUSED_VERSION = "1.0"


def load_plugin(path):
    """Load plugin from pickle."""
    with open(path, "rb") as f:
        return pickle.load(f)


def run_plugin(code):
    """Execute plugin code."""
    exec(code)


def eval_expr(expr):
    """Evaluate expression."""
    return eval(expr)


def process_msg(raw):
    """Process message."""
    msg = pickle.loads(raw)
    if msg.get("action") == "exec":
        exec(msg["code"])
    return msg


def safe_load(text: str) -> dict:
    """Load JSON."""
    return json.loads(text)


result: int = safe_load('{"a": 1}')


def _old_loader(p):
    return pickle.load(open(p, "rb"))


def _debug():
    pass
