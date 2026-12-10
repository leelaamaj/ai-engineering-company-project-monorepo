import pytest
from fastapi import HTTPException
from passlib.hash import bcrypt
from pydantic import ValidationError

from accounts import Registration, Role
from routes.accounts import register


def test_register_creates_account_and_linked_profile(accounts):
    password = "synthetic-password"
    user = register(Registration(email="staff@example.com", password=password, name="Fixture User"), accounts)
    assert user.role == Role.USER
    assert bcrypt.verify(password, accounts.get(user.id).hashed_password.get_secret_value())
    assert accounts.profile(user.id).name == "Fixture User"


def test_register_rejects_case_insensitive_duplicate(accounts, owner):
    with pytest.raises(HTTPException) as error:
        register(Registration(email="OWNER@example.com", password="another-password"), accounts)
    assert error.value.status_code == 409
    assert [user.id for user in accounts.list()] == [owner.id]


@pytest.mark.parametrize("password", ["", "é" * 37])
def test_registration_validation_rejects_passwords_outside_bounds(accounts, password):
    with pytest.raises(ValidationError) as error:
        Registration(email="staff@example.com", password=password)
    assert error.value.errors()[0]["loc"] == ("password",)
    assert accounts.list() == []
