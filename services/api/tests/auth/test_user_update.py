import pytest
from fastapi import HTTPException
from passlib.hash import bcrypt

from accounts import UserUpdate
from routes.accounts import update_user


def test_owner_changes_email_and_password(accounts, owner):
    updated = update_user(
        owner.id, UserUpdate(email="new@example.com", password="new-synthetic-password"), owner, accounts,
    )
    assert accounts.get_by_email(owner.email) is None
    assert accounts.get_by_email("new@example.com").id == updated.id
    assert bcrypt.verify("new-synthetic-password", updated.hashed_password.get_secret_value())


def test_empty_update_preserves_account(accounts, owner):
    assert update_user(owner.id, UserUpdate(), owner, accounts) == owner


def test_duplicate_update_preserves_original_email(accounts, owner, other):
    with pytest.raises(HTTPException) as error:
        update_user(owner.id, UserUpdate(email=other.email.upper()), owner, accounts)
    assert error.value.status_code == 409
    assert accounts.get(owner.id).email == owner.email


def test_other_user_cannot_update_account(accounts, owner, other):
    with pytest.raises(HTTPException) as error:
        update_user(owner.id, UserUpdate(email="new@example.com"), other, accounts)
    assert error.value.status_code == 403
    assert accounts.get(owner.id) == owner
