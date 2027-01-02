"""One-time codes by email (Brevo) or SMS (Twilio). Both use HTTPS.

Render's free plan blocks SMTP ports, so email is sent through a web API.
"""
import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend.app.models.entities import AccountPhone

log = logging.getLogger("uvicorn.error")


def debug() -> bool:
    """Local testing only: codes are written to the server log."""
    return os.getenv("OTP_DEBUG", "").lower() == "true"


def channels() -> list[str]:
    found = []
    if debug() or (os.getenv("BREVO_API_KEY") and os.getenv("EMAIL_FROM")):
        found.append("email")
    if debug() or all(os.getenv(k) for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM")):
        found.append("phone")
    return found


def is_verified(db, user) -> bool:
    phone = db.get(AccountPhone, user.id)
    return bool(user.email_verified or (phone and phone.verified))


def verification_needed(db, user) -> bool:
    required = os.getenv("REQUIRE_VERIFICATION", "").lower() == "true"
    return required and bool(channels()) and not is_verified(db, user)


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def code_hash(code: str, destination: str) -> str:
    key = os.getenv("JWT_SECRET_KEY", "").encode()
    return hmac.new(key, f"{destination}:{code}".encode(), hashlib.sha256).hexdigest()


def send_code(channel: str, destination: str, code: str) -> None:
    """Raises OSError when the provider refuses or cannot be reached."""
    if debug():
        log.warning("OTP_DEBUG: code for %s is %s", destination, code)
        return
    text = f"Your Twiggy code is {code}. It expires in 10 minutes."
    if channel == "email":
        request = Request(
            "https://api.brevo.com/v3/smtp/email",
            data=json.dumps({
                "sender": {"name": "Twiggy", "email": os.environ["EMAIL_FROM"]},
                "to": [{"email": destination}],
                "subject": "Your Twiggy code",
                "textContent": text,
            }).encode(),
            headers={"api-key": os.environ["BREVO_API_KEY"], "content-type": "application/json"},
        )
    else:
        sid = os.environ["TWILIO_ACCOUNT_SID"]
        auth = base64.b64encode(f"{sid}:{os.environ['TWILIO_AUTH_TOKEN']}".encode()).decode()
        request = Request(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            data=urlencode({"To": f"+91{destination}", "From": os.environ["TWILIO_FROM"], "Body": text}).encode(),
            headers={"Authorization": f"Basic {auth}"},
        )
    with urlopen(request, timeout=10):
        pass
