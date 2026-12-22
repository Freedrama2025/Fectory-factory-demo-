from src.schemas import RegisterRequest, LoginRequest, AuthResponse, TokenRefreshResponse
from pydantic import ValidationError

def test_register_schema():
    req = RegisterRequest(email="user@example.com", password="pass1234")
    assert req.email == "user@example.com"
    assert req.password == "pass1234"
    
    try:
        RegisterRequest(email="invalid", password="pass")
        assert False, "Should have raised"
    except ValidationError:
        pass

def test_login_schema():
    req = LoginRequest(email="user@example.com", password="pass1234")
    assert req.email == "user@example.com"

def test_auth_response():
    resp = AuthResponse(user_id=1, email="user@example.com")
    assert resp.user_id == 1
    assert resp.email == "user@example.com"
