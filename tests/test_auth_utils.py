import pytest
from src.auth import hash_password, verify_password, create_access_token, decode_access_token, create_refresh_token, hash_refresh_token, SECRET_KEY, ALGORITHM
from jose import jwt

def test_password_hashing():
    password = "securePass123!@#"
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    
    assert hash1 != hash2
    assert hash1.startswith("pbkdf2_sha256$")
    
    assert verify_password(password, hash1)
    assert verify_password(password, hash2)
    
    assert not verify_password("wrong", hash1)
    assert not verify_password("", hash1)

def test_access_token_lifecycle():
    user_id = 42
    token = create_access_token(user_id)
    assert isinstance(token, str)
    assert len(token) > 100
    
    decoded = decode_access_token(token)
    assert decoded == user_id
    
    wrong_type = jwt.encode({"sub": "42", "type": "refresh"}, SECRET_KEY, algorithm=ALGORITHM)
    assert decode_access_token(wrong_type) is None
    
    assert decode_access_token(token[:-5] + "xxxxx") is None

def test_refresh_token():
    token = create_refresh_token()
    assert len(token) >= 32
    hashed = hash_refresh_token(token)
    assert len(hashed) == 64
    assert hash_refresh_token(token) == hashed
    assert hash_refresh_token(token + "x") != hashed
