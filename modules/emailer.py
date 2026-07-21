"""
emailer.py -- optional "send report by email" feature. Send-only, no
inbound parsing (see portfolio roadmap decision). Reads SMTP credentials
from Streamlit secrets or environment variables -- never hardcoded, and
never handled by anyone but you when you deploy.

Required secrets/env vars (all optional -- feature just stays disabled
if any is missing):
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
"""

import os
import smtplib
from email.mime.text import MIMEText

try:
    import streamlit as st
    _secrets = st.secrets
except Exception:
    _secrets = {}


def _get(key):
    try:
        if key in _secrets:
            return _secrets[key]
    except Exception:
        pass
    return os.environ.get(key)


def is_configured() -> bool:
    return all(_get(k) for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM"))


def send_report(to_address: str, subject: str, body_text: str) -> None:
    if not is_configured():
        raise RuntimeError(
            "Email não configurado. Defina SMTP_HOST, SMTP_PORT, SMTP_USER, "
            "SMTP_PASSWORD e SMTP_FROM em .streamlit/secrets.toml (ou variáveis de ambiente)."
        )
    host = _get("SMTP_HOST")
    port = int(_get("SMTP_PORT"))
    user = _get("SMTP_USER")
    password = _get("SMTP_PASSWORD")
    sender = _get("SMTP_FROM")

    msg = MIMEText(body_text)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_address

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(sender, [to_address], msg.as_string())
