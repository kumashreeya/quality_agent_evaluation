"""Data validation engine."""
import re
import sys


DEPRECATED_MODE = "legacy"


def validate(data, rules, config):
    """Validate data against rules."""
    errors = {}
    for field, rule in rules.items():
        val = data.get(field)
        field_errs = []
        if rule.get("required"):
            if val is None or val == "":
                field_errs.append("required")
                if not rule.get("continue"):
                    errors[field] = field_errs
                    continue
        if val is not None:
            if rule.get("type") == "email":
                if "@" not in str(val):
                    field_errs.append("invalid_email")
                elif "." not in str(val).split("@")[1]:
                    field_errs.append("bad_domain")
            elif rule.get("type") == "phone":
                cleaned = str(val).replace("-", "").replace(" ", "")
                if not cleaned.isdigit():
                    field_errs.append("not_numeric")
                elif len(cleaned) < 10:
                    field_errs.append("too_short")
                elif len(cleaned) > 15:
                    field_errs.append("too_long")
            elif rule.get("type") == "number":
                try:
                    num = float(val)
                    if rule.get("min") is not None:
                        if num < rule["min"]:
                            field_errs.append("below_min")
                    if rule.get("max") is not None:
                        if num > rule["max"]:
                            field_errs.append("above_max")
                except ValueError:
                    field_errs.append("not_a_number")
            elif rule.get("type") == "string":
                if rule.get("min_length"):
                    if len(str(val)) < rule["min_length"]:
                        field_errs.append("too_short")
                if rule.get("max_length"):
                    if len(str(val)) > rule["max_length"]:
                        field_errs.append("too_long")
                if rule.get("pattern"):
                    if not re.match(rule["pattern"], str(val)):
                        field_errs.append("pattern_mismatch")
            elif rule.get("type") == "date":
                if isinstance(val, str):
                    if len(val) != 10:
                        field_errs.append("bad_date_format")
                    elif val[4] != "-" or val[7] != "-":
                        field_errs.append("bad_date_separator")
                    else:
                        parts = val.split("-")
                        if not parts[0].isdigit():
                            field_errs.append("bad_year")
                        elif int(parts[0]) < 1900:
                            field_errs.append("year_too_old")
                        elif int(parts[0]) > 2100:
                            field_errs.append("year_too_future")
                        if not parts[1].isdigit():
                            field_errs.append("bad_month")
                        elif int(parts[1]) < 1 or int(parts[1]) > 12:
                            field_errs.append("month_out_of_range")
                        if not parts[2].isdigit():
                            field_errs.append("bad_day")
                        elif int(parts[2]) < 1 or int(parts[2]) > 31:
                            field_errs.append("day_out_of_range")
            elif rule.get("type") == "url":
                if isinstance(val, str):
                    if not val.startswith("http://") and not val.startswith("https://"):
                        field_errs.append("missing_protocol")
                    elif "." not in val:
                        field_errs.append("no_domain")

        if field_errs:
            errors[field] = field_errs
    return errors


def _old_validate(data):
    return {}
