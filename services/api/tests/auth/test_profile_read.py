import pytest
from fastapi import HTTPException

from routes.accounts import read_my_profile


def test_profile_read_returns_owners_fields(accounts, make_user):
    user = make_user(name="Fixture Analyst", phone="555-0100")
    profile = read_my_profile(user, accounts)
    assert (profile.user_id, profile.name, profile.phone) == (user.id, "Fixture Analyst", "555-0100")


def test_profile_without_optional_values_is_available(accounts, owner):
    profile = read_my_profile(owner, accounts)
    assert profile.user_id == owner.id
    assert (profile.name, profile.phone, profile.address) == (None, None, None)


def test_profile_read_reports_missing_domain_record(accounts, owner, monkeypatch):
    monkeypatch.setattr(accounts, "profile", lambda user_id: None)
    with pytest.raises(HTTPException) as error:
        read_my_profile(owner, accounts)
    assert error.value.status_code == 404
