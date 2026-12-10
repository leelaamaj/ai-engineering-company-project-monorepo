"""Promote an existing account while the single API worker is stopped."""

import argparse
import sys
from json import JSONDecodeError

from pydantic import EmailStr, TypeAdapter, ValidationError

from accounts import Accounts, Role, UserUpdate
from security import AuthSettings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    args = parser.parse_args()
    try:
        email = TypeAdapter(EmailStr).validate_python(args.email)
    except ValidationError:
        print("Error: Enter a valid account email.", file=sys.stderr)
        return 1
    try:
        settings = AuthSettings.load()
    except (RuntimeError, OSError, UnicodeError):
        print("Error: Could not load account settings. Check the API configuration.", file=sys.stderr)
        return 1

    accounts = Accounts(settings.account_path)
    try:
        user = accounts.get_by_email(email)
    except (OSError, JSONDecodeError, UnicodeError, ValidationError, KeyError, TypeError):
        print("Error: Could not read the account database. Check the database file.", file=sys.stderr)
        return 1
    if user is None or not user.is_active:
        print("Error: Active user not found. Check the account email.", file=sys.stderr)
        return 1

    try:
        updated = accounts.update(user.id, UserUpdate(role=Role.ADMIN))
    except (OSError, JSONDecodeError, UnicodeError, ValidationError, KeyError, TypeError):
        print("Error: Could not update the account. Check the database file and permissions.", file=sys.stderr)
        return 1
    if updated is None:
        print("Error: The account no longer exists. Verify it and try again.", file=sys.stderr)
        return 1

    print("Promoted the account to administrator.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
