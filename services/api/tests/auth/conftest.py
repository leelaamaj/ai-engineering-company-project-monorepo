import pytest

from accounts import Accounts, Registration, Role, UserUpdate
from security import AuthSettings


@pytest.fixture
def settings(tmp_path):
    return AuthSettings("synthetic-test-key-for-trackflow" * 2, 5, tmp_path / "accounts.json")


@pytest.fixture
def accounts(settings):
    return Accounts(settings.account_path)


@pytest.fixture
def make_user(accounts):
    def create(email="owner@example.com", *, password="synthetic-password", role=Role.USER, **fields):
        user = accounts.create(Registration(email=email, password=password, **fields))
        if role == Role.USER:
            return user
        return accounts.update(user.id, UserUpdate(role=role))

    return create


@pytest.fixture
def owner(make_user):
    return make_user()


@pytest.fixture
def admin(make_user):
    return make_user("admin@example.com", role=Role.ADMIN)


@pytest.fixture
def other(make_user):
    return make_user("other@example.com")
