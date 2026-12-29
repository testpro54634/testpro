import pytest
from app.security import hash_password, verify_password

def test_password_hash_and_verify():
    password = "correct horse battery staple"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong password", hashed)

def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("short")
