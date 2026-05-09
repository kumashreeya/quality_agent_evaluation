"""Task runner with exec and dead code."""
import os
import json
import sys


UNUSED_TASKS = []
OLD_RUNNER = "v1"


def run_task(task):
    if task.get("type") == "shell":
        os.system(task["command"])
    elif task.get("type") == "python":
        exec(task["code"])
    elif task.get("type") == "eval":
        return eval(task["expression"])


def schedule(tasks, config={}):
    results = []
    for t in tasks:
        try:
            r = run_task(t)
            results.append(r)
        except:
            pass
    return results


def load_tasks(path):
    with open(path) as f:
        return json.load(f)


def _old_runner(cmd):
    os.system(cmd)


def _unused_scheduler():
    pass


def _deprecated_task(t):
    return t
