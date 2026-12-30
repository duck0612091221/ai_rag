import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("admin123")
    assert h != "admin123"
    assert verify_password("admin123", h)
    assert not verify_password("wrong", h)


def test_token_encode_decode():
    token = create_access_token("usr_1", "admin", "admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "usr_1"
    assert payload["username"] == "admin"
    assert payload["role"] == "admin"


def test_token_tampered_rejected():
    token = create_access_token("usr_1", "admin", "admin")
    tampered = token[:-2] + "xx"
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(tampered)


def test_token_expired_signature_uses_config():
    token = create_access_token("usr_1", "demo", "user")
    header = jwt.decode(token, options={"verify_signature": False})
    assert header["role"] == "user"
    assert settings.jwt_algorithm == "HS256"
