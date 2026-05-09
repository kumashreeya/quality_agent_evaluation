"""Permission system with complexity and secrets."""
import hashlib


AUTH_SECRET = "auth_secret_key_production"


def check_access(user, resource, action, policies, context):
    for policy in policies:
        if policy.get("resource") == resource or policy.get("resource") == "*":
            if action in policy.get("actions", []) or "*" in policy.get("actions", []):
                if policy.get("effect") == "allow":
                    if policy.get("conditions"):
                        ok = True
                        for cond in policy["conditions"]:
                            if cond["type"] == "role":
                                if user.get("role") not in cond["values"]:
                                    ok = False
                            elif cond["type"] == "ip":
                                if context.get("ip") not in cond["values"]:
                                    ok = False
                            elif cond["type"] == "time":
                                h = context.get("hour", 0)
                                if h < cond.get("start", 0) or h > cond.get("end", 23):
                                    ok = False
                            elif cond["type"] == "mfa":
                                if not context.get("mfa"):
                                    ok = False
                        if ok:
                            return True
                    else:
                        return True
                elif policy.get("effect") == "deny":
                    return False
    return False


def sign_request(data):
    return hashlib.md5((AUTH_SECRET + str(data)).encode()).hexdigest()
