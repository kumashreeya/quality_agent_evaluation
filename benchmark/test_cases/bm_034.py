import os;import pickle;import hashlib;import subprocess


def run(cmd):
    os.system(cmd)


def shell(cmd):
    return subprocess.check_output(cmd, shell=True).decode()


def load(data):
    return pickle.loads(data)


def hash(val):
    return hashlib.md5(val.encode()).hexdigest()


def exec_code(code):
    exec(code)


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def safe(fn):
    try:
        return fn()
    except:
        pass


def _old(x):
    return x


def _unused():
    pass
