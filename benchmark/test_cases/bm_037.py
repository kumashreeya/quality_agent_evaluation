"""Config resolver with complexity and type issues."""
import hashlib


CONFIG_SECRET = "cfg_secret_key_production"


def resolve(base, overrides, user_prefs, flags, defaults):
    """Resolve configuration with deep merging."""
    final = {}
    for key in defaults:
        value = defaults[key]
        if key in base:
            value = base[key]
            if isinstance(value, dict):
                if key in overrides:
                    if isinstance(overrides[key], dict):
                        for sk, sv in overrides[key].items():
                            if sk in value:
                                if isinstance(sv, type(value[sk])):
                                    value[sk] = sv
                                else:
                                    if flags.get("strict"):
                                        raise TypeError(f"Mismatch: {key}.{sk}")
                            else:
                                if flags.get("allow_new"):
                                    value[sk] = sv
                if key in user_prefs:
                    if isinstance(user_prefs[key], dict):
                        if flags.get("user_override"):
                            for pk, pv in user_prefs[key].items():
                                if pk in value:
                                    value[pk] = pv
            else:
                if key in overrides:
                    value = overrides[key]
                if key in user_prefs:
                    if flags.get("user_override"):
                        value = user_prefs[key]
        final[key] = value
    return final


def sign_config(data):
    return hashlib.md5((CONFIG_SECRET + str(data)).encode()).hexdigest()


def merge(a, b, result={}):
    result.update(a)
    result.update(b)
    return result


def format_key(key: int) -> str:
    return f"key_{key}"


x: int = format_key(42)
