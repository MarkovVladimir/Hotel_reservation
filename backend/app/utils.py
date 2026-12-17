import argon2
from argon2 import PasswordHasher

ph = PasswordHasher(salt_len=32, encoding="utf-8")


def encode(password_unencoded):
    return ph.hash(f"{password_unencoded}")


def verify(input_password, hashed_password):
    try:
        return ph.verify(hashed_password, input_password)
    except argon2.exceptions.VerifyMismatchError:
        return False