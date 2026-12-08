"""Public registration and login, plus protected account and profile routes."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm
from passlib.hash import bcrypt
from pydantic import BaseModel, EmailStr, SecretStr

from accounts import DuplicateEmail, Identity, Password, Profile, ProfileFields, Registration, Role, User, UserUpdate, UserView
from password_reset import RESET_CONFIRMATION, request_reset, reset_claims, token_digest
from security import AccountService, CurrentUser, Settings, issue_token, unauthorized


auth = APIRouter(prefix="/auth", tags=["Authentication"])
users = APIRouter(prefix="/users", tags=["Users"])
profiles = APIRouter(prefix="/profiles", tags=["Profiles"])


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


def require_owner_or_admin(actor: User, target: UUID) -> None:
    if actor.id != target and actor.role != Role.ADMIN:
        raise HTTPException(403, "Access to this user is forbidden.")


def require_user(user: User | None) -> User:
    if user is None:
        raise HTTPException(404, "User not found.")
    return user


def require_profile(profile: Profile | None) -> Profile:
    if profile is None:
        raise HTTPException(404, "Profile not found.")
    return profile


@users.post("", response_model=UserView, status_code=201)
def register(payload: Registration, accounts: AccountService):
    try:
        return accounts.create(payload)
    except DuplicateEmail:
        raise HTTPException(409, "Email is already registered.") from None


@users.get("", response_model=list[UserView])
def list_users(actor: CurrentUser, accounts: AccountService):
    if actor.role != Role.ADMIN:
        raise HTTPException(403, "Administrator access is required.")
    return accounts.list()


@users.get("/{user_id}", response_model=UserView)
def read_user(user_id: UUID, actor: CurrentUser, accounts: AccountService):
    require_owner_or_admin(actor, user_id)
    return require_user(accounts.get(user_id))


@users.put("/{user_id}", response_model=UserView)
def update_user(user_id: UUID, payload: UserUpdate, actor: CurrentUser, accounts: AccountService):
    require_owner_or_admin(actor, user_id)
    if "role" in payload.model_fields_set and actor.role != Role.ADMIN:
        raise HTTPException(403, "Only an administrator may change roles.")
    try:
        return require_user(accounts.update(user_id, payload))
    except DuplicateEmail:
        raise HTTPException(409, "Email is already registered.") from None


@users.delete("/{user_id}", status_code=204)
def delete_user(user_id: UUID, actor: CurrentUser, accounts: AccountService):
    require_owner_or_admin(actor, user_id)
    if not accounts.delete(user_id):
        raise HTTPException(404, "User not found.")


@auth.post("/login")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    accounts: AccountService,
    settings: Settings,
    response: Response,
) -> AccessToken:
    password = form.password
    if not 8 <= len(password.encode("utf-8")) <= 72 or "\x00" in password:
        raise unauthorized()
    user = accounts.get_by_email(form.username)
    if user is None:
        bcrypt.hash(password)
        raise unauthorized()
    if not bcrypt.verify(password, user.hashed_password.get_secret_value()) or not user.is_active:
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return AccessToken(access_token=issue_token(user, settings))


@auth.get("/me")
def current_identity(actor: CurrentUser, accounts: AccountService) -> Identity:
    profile = require_profile(accounts.profile(actor.id))
    return Identity(**actor.model_dump(exclude={"hashed_password"}), profile=profile)


@profiles.get("/me")
def read_my_profile(actor: CurrentUser, accounts: AccountService) -> Profile:
    return require_profile(accounts.profile(actor.id))


@profiles.put("/me")
def update_my_profile(payload: ProfileFields, actor: CurrentUser, accounts: AccountService) -> Profile:
    return require_profile(accounts.update_profile(actor.id, payload))


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: SecretStr
    new_password: Password


class ChangePassword(BaseModel):
    current_password: SecretStr
    new_password: Password


@auth.post("/forgot-password")
def forgot_password(payload: ForgotPassword, background: BackgroundTasks, accounts: AccountService, settings: Settings):
    background.add_task(request_reset, payload.email, accounts, settings)
    return {"message": RESET_CONFIRMATION}


@auth.post("/reset-password")
def reset_password(payload: ResetPassword, accounts: AccountService, settings: Settings):
    token = payload.token.get_secret_value()
    claims = reset_claims(token, settings)
    if claims is None or not accounts.redeem_reset(
        claims[0], token_digest(token), claims[1], payload.new_password
    ):
        raise HTTPException(400, "This reset link is invalid or has expired.")
    return {"message": "Password reset. Sign in with your new password."}


@auth.post("/change-password")
def change_password(payload: ChangePassword, actor: CurrentUser, accounts: AccountService):
    if not accounts.change_password(actor, payload.current_password, payload.new_password):
        raise HTTPException(400, "The current password is incorrect.")
    return {"message": "Password changed."}
