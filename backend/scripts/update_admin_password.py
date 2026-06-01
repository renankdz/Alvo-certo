"""Secure admin password update script."""

import argparse
import getpass
from datetime import datetime

from backend.app.db import get_session_factory
from backend.app.models import User
from backend.security.password import hash_password

MIN_PASSWORD_LENGTH = 12


def prompt_password() -> str:
    while True:
        password = getpass.getpass("New password: ")
        confirmation = getpass.getpass("Confirm password: ")

        if password != confirmation:
            print("Passwords do not match. Please try again.")
            continue

        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
            continue

        if password.isalpha() or password.isdigit():
            print("Password should include a mix of letters, digits, and symbols.")
            continue

        return password


def update_password(email: str) -> None:
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        user = session.query(User).filter(User.email == email).one_or_none()
        if user is None:
            print(f"No user found with email '{email}'.")
            return

        raw_password = prompt_password()
        user.password_hash = hash_password(raw_password)
        user.password_updated_at = datetime.utcnow()
        session.add(user)
        session.commit()

    print(f"Password updated successfully for '{email}'.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update the password for an admin user securely."
    )
    parser.add_argument(
        "--email",
        default="admin@alvo-certo.local",
        help="Email of the admin user to update.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(
        "Updating password for:",
        args.email,
    )
    print("Please enter a secure password. It will not be shown as you type.")
    update_password(args.email)


if __name__ == "__main__":
    main()
