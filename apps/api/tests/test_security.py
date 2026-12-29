import pytest

from app.security import create_opaque_token, digest_token, hash_password, verify_password


def test_password_hash_and_verify():
    password = "correct horse battery staple"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong password", hashed)


def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("short")


def test_opaque_token_is_random_and_only_digest_is_persisted():
    first = create_opaque_token()
    second = create_opaque_token()
    assert first != second
    assert len(digest_token(first)) == 64
    assert digest_token(first) != first
    assert digest_token(first) == digest_token(first)


def test_empty_token_is_rejected():
    with pytest.raises(ValueError):
        digest_token("")
