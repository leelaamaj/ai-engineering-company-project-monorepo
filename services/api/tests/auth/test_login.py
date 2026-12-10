import pytest
from fastapi import HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt

from routes.accounts import login


def credentials(username, password):
    return OAuth2PasswordRequestForm(username=username, password=password)


def test_login_issues_configured_token_for_user(accounts, owner, settings):
    token = login(credentials(owner.email, "synthetic-password"), accounts, settings, Response())
    claims = jwt.decode(token.access_token, settings.secret, algorithms=["HS256"])
    assert claims["sub"] == str(owner.id)
    assert claims["exp"] - claims["iat"] == settings.expiry_minutes * 60


def test_login_accepts_minimum_password_and_normalizes_email(accounts, make_user, settings):
    user = make_user(password="abcdefgh")
    token = login(credentials(user.email.upper(), "abcdefgh"), accounts, settings, Response())
    assert jwt.decode(token.access_token, settings.secret, algorithms=["HS256"])["sub"] == str(user.id)


@pytest.mark.parametrize(("email", "password"), [
    ("owner@example.com", ""),
    ("owner@example.com", "incorrect-password"),
    ("missing@example.com", "synthetic-password"),
])
def test_login_refuses_invalid_credentials(accounts, owner, settings, email, password):
    with pytest.raises(HTTPException) as error:
        login(credentials(email, password), accounts, settings, Response())
    assert error.value.status_code == 401
