from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from jose import jwt
from tinydb import Query

from security import get_current_user, issue_token


def test_generated_token_resolves_to_its_account(accounts, owner, settings):
    assert get_current_user(issue_token(owner, settings), accounts, settings) == owner


def test_existing_token_is_rejected_after_account_is_deactivated(accounts, owner, settings):
    token = issue_token(owner, settings)
    accounts.users.update({"is_active": False}, Query().id == str(owner.id))
    with pytest.raises(HTTPException) as error:
        get_current_user(token, accounts, settings)
    assert error.value.status_code == 401


def test_expired_token_is_rejected_without_a_clock_delay(accounts, owner, settings):
    expired = jwt.encode(
        {"sub": str(owner.id), "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.secret, algorithm="HS256",
    )
    with pytest.raises(HTTPException) as error:
        get_current_user(expired, accounts, settings)
    assert error.value.status_code == 401


@pytest.mark.parametrize("token", [None, "malformed-test-token"])
def test_missing_or_malformed_token_is_rejected(accounts, settings, token):
    with pytest.raises(HTTPException) as error:
        get_current_user(token, accounts, settings)
    assert error.value.status_code == 401
