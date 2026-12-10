import pytest
from fastapi import HTTPException

from routes.accounts import current_identity
from security import get_current_user, issue_token


def test_current_identity_returns_account_and_its_profile(accounts, make_user, settings):
    user = make_user(name="Fixture Analyst")
    actor = get_current_user(issue_token(user, settings), accounts, settings)
    result = current_identity(actor, accounts)
    assert result.id == result.profile.user_id == user.id
    assert result.profile.name == "Fixture Analyst"


def test_identity_preserves_unset_optional_fields(accounts, owner):
    assert current_identity(owner, accounts).profile.phone is None


def test_identity_reports_missing_profile(accounts, owner, monkeypatch):
    monkeypatch.setattr(accounts, "profile", lambda user_id: None)
    with pytest.raises(HTTPException) as error:
        current_identity(owner, accounts)
    assert error.value.status_code == 404
