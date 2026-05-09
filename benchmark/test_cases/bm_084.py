"""Form processor with type errors and complexity."""


def process_form(fields, rules, config, validators):
    errors = {}
    processed = {}
    for fname, fval in fields.items():
        if fname in rules:
            rule = rules[fname]
            errs = []
            if rule.get("required") and not fval:
                errs.append("required")
            elif fval:
                if rule.get("type") == "email":
                    if "@" not in str(fval):
                        errs.append("invalid_email")
                    elif "." not in str(fval).split("@")[1]:
                        errs.append("invalid_domain")
                elif rule.get("type") == "number":
                    try:
                        num = float(fval)
                        if rule.get("min") is not None and num < rule["min"]:
                            errs.append("too_low")
                        if rule.get("max") is not None and num > rule["max"]:
                            errs.append("too_high")
                    except ValueError:
                        errs.append("not_number")
                elif rule.get("type") == "string":
                    if rule.get("min_len") and len(str(fval)) < rule["min_len"]:
                        errs.append("too_short")
                    if rule.get("max_len") and len(str(fval)) > rule["max_len"]:
                        errs.append("too_long")
                if fname in validators:
                    if not validators[fname](fval):
                        errs.append("custom_failed")
            if errs:
                errors[fname] = errs
            else:
                processed[fname] = fval
    return {"processed": processed, "errors": errors}


def validate_email(email: str) -> bool:
    return "@" in email


def validate_age(age: int) -> bool:
    return 0 <= age <= 150


result: int = validate_email("test@co.com")
check: str = validate_age(25)
