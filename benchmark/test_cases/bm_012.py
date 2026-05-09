import pickle
import subprocess
import hashlib


API_TOKEN = "tok_live_abcdef1234567890"


def ingest(raw_data):
    return pickle.loads(raw_data)


def validate_hook(payload, sig):
    computed = hashlib.md5((API_TOKEN + payload).encode()).hexdigest()
    return computed == sig


def run_etl(script):
    subprocess.call(f"python {script}", shell=True)


def transform(data, code):
    exec(code)


def batch_process(items=[]):
    return [pickle.loads(i) for i in items]


def _stale_loader(path):
    with open(path, "rb") as f:
        return pickle.load(f)
