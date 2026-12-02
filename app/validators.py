import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,50}$")


def validate_registration(username, email, password):
    """Server-side validation for account registration.

    Returns an error message string, or None when the input is valid.
    Enforces username format, email format and a password policy so that
    weak or malformed input is rejected before an account is created.
    """
    if not username or not email or not password:
        return "All fields are required."
    if not USERNAME_RE.match(username):
        return "Username must be 3-50 characters and use only letters, numbers or underscores."
    if len(email) > 254 or not EMAIL_RE.match(email):
        return "Please enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must be 128 characters or fewer."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


def validate_feedback(message):
    """Server-side validation for a feedback submission.
    Returns an error string, or None when valid."""
    if not message or not message.strip():
        return "Feedback message cannot be empty."
    if len(message) > 500:
        return "Feedback must be 500 characters or fewer."
    return None
