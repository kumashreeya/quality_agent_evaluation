import subprocess
import pickle
import os
import sys
import json


OLD_SCRIPT = "/var/old/run.sh"
UNUSED_PID = None


def run_job(cmd):
    subprocess.call(cmd, shell=True)


def check_service(name):
    return subprocess.check_output(f"systemctl status {name}", shell=True).decode()


def save_state(state, path):
    with open(path, "wb") as f:
        pickle.dump(state, f)


def load_state(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def schedule(cmd, delay):
    os.system(f"sleep {delay} && {cmd} &")


def _old_runner(script):
    os.system(f"bash {script}")


def _unused_check():
    return os.popen("uptime").read()


def _deprecated_save(data):
    pass
