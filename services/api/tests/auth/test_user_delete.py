import pytest
from fastapi import HTTPException

from routes.accounts import delete_user


def test_owner_deletes_account_and_linked_profile(accounts, owner):
    delete_user(owner.id, owner, accounts)
    assert accounts.get(owner.id) is None
    assert accounts.profile(owner.id) is None


def test_admin_repeat_delete_reports_not_found(accounts, owner, admin):
    delete_user(owner.id, admin, accounts)
    with pytest.raises(HTTPException) as error:
        delete_user(owner.id, admin, accounts)
    assert error.value.status_code == 404


def test_other_user_cannot_delete_account(accounts, owner, other):
    with pytest.raises(HTTPException) as error:
        delete_user(owner.id, other, accounts)
    assert error.value.status_code == 403
    assert accounts.get(owner.id) == owner
    assert accounts.profile(owner.id) is not None
