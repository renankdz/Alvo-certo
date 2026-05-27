"""Password hashing and verification using Argon2id."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


ph = PasswordHasher()


def hash_password(raw_password: str) -> str:
    return ph.hash(raw_password)


def verify_password(raw_password: str, hashed_password: str) -> bool:
    try:
        return ph.verify(hashed_password, raw_password)
    except VerifyMismatchError:
        return False
