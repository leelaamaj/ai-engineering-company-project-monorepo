"""Promote an existing account while the single API worker is stopped."""

import argparse

from accounts import Accounts, Role, UserUpdate
from security import AuthSettings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    args = parser.parse_args()
    accounts = Accounts(AuthSettings.load().account_path)
    user = accounts.get_by_email(args.email)
    if user is None or not user.is_active:
        parser.error("Active user not found.")
    accounts.update(user.id, UserUpdate(role=Role.ADMIN))
    print(f"Promoted account {user.id}.")


if __name__ == "__main__":
    main()
