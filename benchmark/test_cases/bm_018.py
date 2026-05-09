import yaml
import requests
import ssl


def load_config(path):
    with open(path) as f:
        return yaml.load(f, Loader=yaml.Loader)


def fetch(url):
    return requests.get(url, verify=False).json()


def post(url, data):
    return requests.post(url, json=data, verify=False)


def download(url, dest):
    r = requests.get(url, verify=False, stream=True)
    with open(dest, "wb") as f:
        for chunk in r.iter_content(1024):
            f.write(chunk)


def create_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def merge_configs(a, b, result={}):
    result.update(a)
    result.update(b)
    return result
