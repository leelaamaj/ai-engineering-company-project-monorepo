from uuid import uuid4

import pytest
from fastapi import HTTPException

from routes.accounts import read_user


def test_owner_can_read_their_account(accounts, owner):
    assert read_user(owner.id, owner, accounts).email == owner.email


def test_admin_read_of_missing_user_reports_not_found(accounts, admin):
    with pytest.raises(HTTPException) as error:
        read_user(uuid4(), admin, accounts)
    assert error.value.status_code == 404


def test_other_user_cannot_read_account(accounts, owner, other):
    with pytest.raises(HTTPException) as error:
        read_user(owner.id, other, accounts)
    assert error.value.status_code == 403
