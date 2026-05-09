"""Job queue with pickle, subprocess, and dead code."""
import pickle
import subprocess
import os
import sys
import json


UNUSED_QUEUE = "/tmp/queue"
OLD_WORKER = "v1"


def submit(job):
    if job.get("type") == "shell":
        subprocess.call(job["cmd"], shell=True)
    elif job.get("type") == "python":
        exec(job["code"])


def process_queue(queue_data):
    jobs = pickle.loads(queue_data)
    results = []
    for job in jobs:
        try:
            submit(job)
            results.append({"status": "ok"})
        except:
            results.append({"status": "error"})
    return results


def save_queue(jobs, path):
    with open(path, "wb") as f:
        pickle.dump(jobs, f)


def load_queue(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def _old_worker(cmd):
    os.system(cmd)


def _unused_processor():
    pass


def _deprecated():
    pass
