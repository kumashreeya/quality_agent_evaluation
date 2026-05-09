import os


UNUSED_FLAG = True


def validate_name(name):
    if name is None:
        return False, "Name is required"
    if not isinstance(name, str):
        return False, "Name must be a string"
    if len(name) < 2:
        return False, "Name too short"
    if len(name) > 100:
        return False, "Name too long"
    return True, "OK"


def validate_email(email):
    if email is None:
        return False, "Email is required"
    if not isinstance(email, str):
        return False, "Email must be a string"
    if len(email) < 2:
        return False, "Email too short"
    if len(email) > 100:
        return False, "Email too long"
    if "@" not in email:
        return False, "Invalid email"
    return True, "OK"


def validate_phone(phone):
    if phone is None:
        return False, "Phone is required"
    if not isinstance(phone, str):
        return False, "Phone must be a string"
    if len(phone) < 2:
        return False, "Phone too short"
    if len(phone) > 100:
        return False, "Phone too long"
    return True, "OK"


def validate_address(address):
    if address is None:
        return False, "Address is required"
    if not isinstance(address, str):
        return False, "Address must be a string"
    if len(address) < 2:
        return False, "Address too short"
    if len(address) > 100:
        return False, "Address too long"
    return True, "OK"


def format_result(valid: bool, msg: str) -> int:
    return f"{valid}: {msg}"


x: int = format_result(True, "OK")
