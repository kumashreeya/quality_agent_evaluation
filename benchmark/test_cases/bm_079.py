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
