"""Contact-form logic: validation, abuse limits and SMTP delivery (no Streamlit rendering)."""
from __future__ import annotations

import os
import re
import smtplib
import time
from email.message import EmailMessage
from urllib.parse import urlencode

RECIPIENT = "ajeetk095@gmail.com"
COOLDOWN_SECONDS = 60
LIMITS = {"name": 80, "email": 254, "subject": 120, "message": 5000}
_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
ALIASES = {
    "host": ["SMTP_HOST", "EMAIL_HOST", "MAIL_HOST"],
    "port": ["SMTP_PORT", "EMAIL_PORT", "MAIL_PORT"],
    "user": ["SMTP_USER", "SMTP_USERNAME", "EMAIL_USER", "EMAIL_ADDRESS", "GMAIL_USER", "MAIL_USER", "EMAIL"],
    "password": ["SMTP_PASSWORD", "SMTP_PASS", "EMAIL_PASSWORD", "EMAIL_PASS", "GMAIL_APP_PASSWORD", "APP_PASSWORD", "MAIL_PASSWORD"],
}


class MissingCredentials(Exception):
    """No SMTP user/password configured."""


def validate(name: str, email: str, subject: str, message: str) -> list[str]:
    errors = []
    if len(name) < 2:
        errors.append("Please enter your name.")
    if not _EMAIL_RE.fullmatch(email):
        errors.append("Please enter a valid email address.")
    if len(subject) < 3:
        errors.append("Please enter a subject.")
    if len(message) < 10:
        errors.append("Message must be at least 10 characters.")
    for field, value in (("name", name), ("email", email), ("subject", subject), ("message", message)):
        if len(value) > LIMITS[field]:
            errors.append(f"The {field} is too long (maximum {LIMITS[field]} characters).")
    return errors


def cooldown_remaining(last_sent: float | None, now: float | None = None) -> int:
    """Seconds the visitor must still wait before sending another message."""
    if not last_sent:
        return 0
    return max(0, int(COOLDOWN_SECONDS - ((now or time.time()) - last_sent)))


def smtp_setting(key: str, secrets, default=None):
    """Look up a setting in [smtp] secrets, flat secrets or environment variables."""
    try:
        section = dict(secrets["smtp"])
    except Exception:
        section = {}

    def flat(name):
        try:
            return secrets.get(name)
        except Exception:
            return None

    candidates = [section.get(key), flat(key)]
    for name in ALIASES[key]:
        candidates += [flat(name), os.environ.get(name)]
    return next((v for v in candidates if v not in (None, "")), default)


def build_message(user: str, name: str, email: str, subject: str, message: str) -> EmailMessage:
    m = EmailMessage()
    m["Subject"] = f"[Portfolio] {subject} – from {name}"
    m["From"] = user
    m["To"] = RECIPIENT
    m["Reply-To"] = email
    m.set_content(f"Name: {name}\nEmail: {email}\nSubject: {subject}\n\n{message}")
    return m


def send_email(secrets, name: str, email: str, subject: str, message: str) -> None:
    host = str(smtp_setting("host", secrets, "smtp.gmail.com")).strip()
    port = int(smtp_setting("port", secrets, 465))
    user, pwd = smtp_setting("user", secrets), smtp_setting("password", secrets)
    if not user or not pwd:
        raise MissingCredentials
    user, pwd = str(user).strip(), str(pwd).replace(" ", "").strip()  # Gmail app passwords display with spaces
    msg = build_message(user, name, email, subject, message)
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20) as srv:
            srv.login(user, pwd)
            srv.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as srv:
            srv.starttls()
            srv.login(user, pwd)
            srv.send_message(msg)


def mailto_link(name: str, email: str, subject: str, message: str) -> str:
    body = f"From: {name} <{email}>\n\n{message}"
    return f"mailto:{RECIPIENT}?{urlencode({'subject': subject, 'body': body})}"
