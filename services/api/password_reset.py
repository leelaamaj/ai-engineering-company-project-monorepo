"""Sign password-reset links and deliver them with Resend."""

import hashlib
import hmac
import json
import logging
from datetime import UTC, datetime, timedelta
from http.client import HTTPException as HTTPClientError
from http.client import HTTPSConnection
from urllib.parse import urlencode, urlsplit
from uuid import UUID, uuid4

from jose import JWTError, jwt

from accounts import Accounts
from security import ALGORITHM, AuthSettings

RESET_EXPIRY_MINUTES = 30
RESET_CONFIRMATION = "If that address is registered, you'll receive a link shortly."
logger = logging.getLogger(__name__)


def signing_key(secret: str) -> bytes:
    return hmac.digest(secret.encode(), b"trackflow-password-reset-v1", "sha256")


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def reset_claims(token: str, settings: AuthSettings) -> tuple[UUID, int] | None:
    if not token or len(token) > 2048:
        return None
    try:
        claims = jwt.decode(
            token,
            signing_key(settings.secret),
            algorithms=[ALGORITHM],
            options={"require_exp": True, "require_sub": True, "require_jti": True},
        )
        return UUID(claims["sub"]), int(claims["exp"])
    except (JWTError, ValueError, TypeError, AttributeError):
        return None


def reset_link(origin: str, token: str) -> str:
    parts = urlsplit(origin)
    if (
        not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or (
            parts.scheme != "https"
            and (parts.scheme != "http" or parts.hostname not in {"localhost", "127.0.0.1", "::1"})
        )
    ):
        raise ValueError("TRACKFLOW_WEB_ORIGIN must be a trusted HTTPS origin or a loopback HTTP origin.")
    return f"{parts.scheme}://{parts.netloc}/reset-password?{urlencode({'token': token})}"


def send_reset_email(settings: AuthSettings, recipient: str, link: str, digest: str) -> None:
    if not settings.resend_api_key:
        logger.warning("Password reset email requires RESEND_API_KEY.")
        return

    message = {
        "from": settings.resend_from_email,
        "to": [recipient],
        "subject": "Reset your TrackFlow password",
        "text": (
            f"Reset your TrackFlow password using this link:\n\n{link}\n\n"
            f"The link expires in {RESET_EXPIRY_MINUTES} minutes. "
            "If you did not request a reset, you can ignore this email."
        ),
    }

    connection = HTTPSConnection("api.resend.com", timeout=8)
    try:
        connection.request(
            "POST", "/emails", body=json.dumps(message),
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "Content-Type": "application/json",
                "Idempotency-Key": f"trackflow-reset-{digest}",
                "User-Agent": "TrackFlow/1.0",
            },
        )
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            logger.warning("Resend rejected a password reset email (HTTP %s).", response.status)
    except (OSError, HTTPClientError):
        logger.warning("Resend could not be reached for password reset delivery.")
    finally:
        connection.close()


def request_reset(email: str, accounts: Accounts, settings: AuthSettings) -> None:
    user = accounts.get_by_email(email)
    if not user or not user.is_active:
        return

    token = jwt.encode(
        {
            "sub": str(user.id),
            "jti": str(uuid4()),
            "exp": datetime.now(UTC) + timedelta(minutes=RESET_EXPIRY_MINUTES),
        },
        signing_key(settings.secret),
        algorithm=ALGORITHM,
    )
    try:
        link = reset_link(settings.web_origin, token)
    except ValueError:
        logger.error("Password reset email requires a valid TRACKFLOW_WEB_ORIGIN.")
        return

    digest = token_digest(token)
    if accounts.save_reset_request(user, digest):
        send_reset_email(settings, user.email, link, digest)
