"""Tiny fixture auth module."""


def login(user: str, password: str) -> bool:
    return bool(user) and bool(password)
