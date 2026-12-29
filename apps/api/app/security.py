import hashlib
import secrets

from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Password must contain 12 to 128 characters")
    return _password_hash.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        return _password_hash.verify(password, encoded_hash)
    except (ValueError, TypeError):
        return False


def create_opaque_token() -> str:
    """Create a high-entropy token; store only its digest in the database."""
    return secrets.token_urlsafe(32)


def digest_token(token: str) -> str:
    if not token or len(token) > 512:
        raise ValueError("Invalid token")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
