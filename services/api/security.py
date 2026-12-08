"""Authentication settings, JWT signing, and FastAPI dependencies."""

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated
from uuid import UUID

from dotenv import dotenv_values
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from accounts import Accounts, User


ALGORITHM = "HS256"
API_DIRECTORY = Path(__file__).resolve().parent
DEFAULT_ACCOUNT_DB = API_DIRECTORY / ".data" / "accounts.json"
bearer = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


@dataclass(frozen=True, repr=False)
class AuthSettings:
    secret: str
    expiry_minutes: int
    account_path: Path
    resend_api_key: str | None = None
    resend_from_email: str = "TrackFlow <onboarding@resend.dev>"
    web_origin: str = "http://127.0.0.1:3000"

    @classmethod
    def load(cls):
        config = dotenv_values(API_DIRECTORY / ".env")
        secret = os.environ.get("JWT_SECRET_KEY", config.get("JWT_SECRET_KEY"))
        if not secret or len(secret.encode("utf-8")) < 32:
            raise RuntimeError("Set JWT_SECRET_KEY to at least 32 bytes in services/api/.env or the environment.")
        expiry = int(os.environ.get(
            "ACCESS_TOKEN_EXPIRE_MINUTES", config.get("ACCESS_TOKEN_EXPIRE_MINUTES") or "30"
        ))
        if expiry <= 0:
            raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")
        path = os.environ.get("AUTH_DB_PATH", config.get("AUTH_DB_PATH")) or DEFAULT_ACCOUNT_DB
        return cls(
            secret,
            expiry,
            Path(path).expanduser().resolve(),
            resend_api_key=os.environ.get("RESEND_API_KEY", config.get("RESEND_API_KEY")),
            resend_from_email=(
                os.environ.get("RESEND_FROM_EMAIL", config.get("RESEND_FROM_EMAIL"))
                or "TrackFlow <onboarding@resend.dev>"
            ),
            web_origin=(
                os.environ.get("TRACKFLOW_WEB_ORIGIN", config.get("TRACKFLOW_WEB_ORIGIN"))
                or "http://127.0.0.1:3000"
            ).rstrip("/"),
        )


def unauthorized() -> HTTPException:
    return HTTPException(401, "Could not validate credentials.", headers={"WWW-Authenticate": "Bearer"})


def get_accounts(request: Request) -> Accounts:
    return request.app.state.accounts


def get_settings(request: Request) -> AuthSettings:
    return request.app.state.auth_settings


AccountService = Annotated[Accounts, Depends(get_accounts)]
Settings = Annotated[AuthSettings, Depends(get_settings)]


def issue_token(user: User, settings: AuthSettings) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(minutes=settings.expiry_minutes)},
        settings.secret,
        algorithm=ALGORITHM,
    )


def get_current_user(
    token: Annotated[str | None, Depends(bearer)], accounts: AccountService, settings: Settings
) -> User:
    if not token:
        raise unauthorized()
    try:
        claims = jwt.decode(
            token, settings.secret, algorithms=[ALGORITHM], options={"require_exp": True, "require_sub": True}
        )
        user_id = UUID(claims["sub"])
        if claims["exp"] <= int(datetime.now(UTC).timestamp()):
            raise unauthorized()
    except (JWTError, ValueError, TypeError, AttributeError):
        raise unauthorized() from None
    user = accounts.get(user_id)
    if user is None or not user.is_active:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
