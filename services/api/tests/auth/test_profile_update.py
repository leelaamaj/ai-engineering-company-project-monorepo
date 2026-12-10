import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from accounts import ProfileFields
from main import create_app
from routes.accounts import update_my_profile


def test_profile_update_persists_new_value(accounts, owner):
    updated = update_my_profile(ProfileFields(name="Updated name"), owner, accounts)
    assert updated.user_id == owner.id
    assert accounts.profile(owner.id).name == "Updated name"


def test_explicit_null_clears_one_field_without_resetting_omitted_fields(accounts, make_user):
    user = make_user(name="Fixture User", phone="555-0100")
    updated = update_my_profile(ProfileFields(phone=None), user, accounts)
    assert (updated.name, updated.phone) == ("Fixture User", None)


def test_unauthenticated_update_preserves_profile(accounts, make_user, settings, tmp_path):
    user = make_user(name="Original name")
    with TestClient(create_app(tmp_path / "suppliers.json", auth_settings=settings)) as client:
        assert client.put("/profiles/me", json={"name": "Rejected change"}).status_code == 401
    assert accounts.profile(user.id).name == "Original name"


def test_update_reports_missing_profile(accounts, owner, monkeypatch):
    monkeypatch.setattr(accounts, "update_profile", lambda user_id, payload: None)
    with pytest.raises(HTTPException) as error:
        update_my_profile(ProfileFields(name="New name"), owner, accounts)
    assert error.value.status_code == 404
