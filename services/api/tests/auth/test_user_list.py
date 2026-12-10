import pytest
from fastapi import HTTPException

from routes.accounts import list_users


def test_admin_lists_accounts(accounts, admin, owner):
    assert {user.id for user in list_users(admin, accounts)} == {admin.id, owner.id}


def test_admin_alone_lists_one_account(accounts, admin):
    assert [user.id for user in list_users(admin, accounts)] == [admin.id]


def test_regular_user_cannot_list_accounts(accounts, owner):
    with pytest.raises(HTTPException) as error:
        list_users(owner, accounts)
    assert error.value.status_code == 403
