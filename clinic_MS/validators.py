"""
validators.py
---------------
Reusable input-validation functions used across all tabs.

Keeping validation logic in one place means every module checks dates,
amounts, and names the same way, and we only have to fix a rule once if
it needs to change.

Each function returns a tuple: (is_valid: bool, error_message: str or None)
This pattern lets calling code do:

    ok, msg = validate_date(my_date_string)
    if not ok:
        messagebox.showwarning("Invalid Input", msg)
        return
"""

import re
from datetime import datetime

DATE_FORMAT = "%Y-%m-%d"
TIME_PATTERN = re.compile(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$")  # HH:MM, 24-hour


def validate_date(date_str, allow_future=True, allow_past=True, field_name="Date"):
    """Check that date_str is a real calendar date in YYYY-MM-DD format.

    allow_future / allow_past let callers restrict dates relative to today
    (e.g. a patient's registration date probably shouldn't be in the future,
    but an appointment date usually should be today or later).
    """
    date_str = (date_str or "").strip()
    if not date_str:
        return False, f"{field_name} is required."

    try:
        parsed = datetime.strptime(date_str, DATE_FORMAT).date()
    except ValueError:
        return False, f"{field_name} must be a valid date in YYYY-MM-DD format (e.g. 2026-06-20)."

    today = datetime.now().date()
    if not allow_future and parsed > today:
        return False, f"{field_name} cannot be in the future."
    if not allow_past and parsed < today:
        return False, f"{field_name} cannot be in the past."

    return True, None


def validate_time(time_str, field_name="Time"):
    """Check that time_str matches 24-hour HH:MM format, e.g. 09:30 or 14:45."""
    time_str = (time_str or "").strip()
    if not time_str:
        return False, f"{field_name} is required."
    if not TIME_PATTERN.match(time_str):
        return False, f"{field_name} must be in 24-hour HH:MM format (e.g. 09:30 or 14:45)."
    return True, None


def validate_amount(amount_str, field_name="Amount", allow_zero=False):
    """Check that amount_str is a valid positive number (for billing)."""
    amount_str = (amount_str or "").strip()
    if not amount_str:
        return False, f"{field_name} is required."

    try:
        value = float(amount_str)
    except ValueError:
        return False, f"{field_name} must be a number (e.g. 25000 or 25000.50)."

    if value < 0:
        return False, f"{field_name} cannot be negative."
    if value == 0 and not allow_zero:
        return False, f"{field_name} must be greater than zero."

    return True, None


def validate_age(age_str, field_name="Age"):
    """Age is optional, but if provided must be a whole number in a sane range."""
    age_str = (age_str or "").strip()
    if not age_str:
        return True, None  # age is optional

    if not age_str.isdigit():
        return False, f"{field_name} must be a whole number."

    value = int(age_str)
    if value < 0 or value > 130:
        return False, f"{field_name} must be between 0 and 130."

    return True, None


def validate_required_text(value, field_name="This field"):
    """Generic check for a required (non-empty) text field, e.g. name."""
    if not (value or "").strip():
        return False, f"{field_name} is required."
    return True, None


def validate_phone(phone_str, field_name="Phone number"):
    """Optional field; if provided, allow digits, spaces, +, and - only."""
    phone_str = (phone_str or "").strip()
    if not phone_str:
        return True, None  # phone is optional

    if not re.match(r"^[\d\s\+\-]+$", phone_str):
        return False, f"{field_name} may only contain digits, spaces, '+' and '-'."
    if len(re.sub(r"[\s\+\-]", "", phone_str)) < 9:
        return False, f"{field_name} looks too short to be valid."

    return True, None
