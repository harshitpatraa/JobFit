from datetime import datetime, timedelta, timezone

import jwt

from app.api.routes import auth as auth_routes
from app.core.config import get_settings
from app.utils.security import make_token

PW = "correct-horse-1"


def register(client, email="a@example.com", pw=PW, name="Ann"):
    return client.post("/api/v1/auth/register", json={"email": email, "password": pw, "name": name})


def hdr(tok):
    return {"Authorization": f"Bearer {tok}"}


def test_register_login_me(client, mailer):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "a@example.com" and body["user"]["is_verified"] is False
    assert "password" not in r.text and "hash" not in r.text
    assert len(mailer.sent) == 1 and "/verify?token=" in mailer.sent[0][2]

    login = client.post("/api/v1/auth/login", json={"email": "A@Example.com", "password": PW})
    assert login.status_code == 200  # email is case-insensitive
    me = client.get("/api/v1/auth/me", headers=hdr(login.json()["access_token"]))
    assert me.status_code == 200 and me.json()["name"] == "Ann"


def test_register_validation_and_duplicates(client):
    assert register(client, pw="short").status_code == 422
    assert register(client, email="not-an-email").status_code == 422
    assert register(client).status_code == 201
    dup = register(client, email="A@example.com")
    assert dup.status_code == 409 and dup.json()["error"] == "email_taken"


def test_login_failures_are_uniform_and_rate_limited(client):
    register(client)
    wrong = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "nope-nope-1"})
    ghost = client.post("/api/v1/auth/login", json={"email": "ghost@example.com", "password": "nope-nope-1"})
    assert wrong.status_code == ghost.status_code == 401 and wrong.json() == ghost.json()
    for _ in range(4):
        client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "bad-bad-bad"})
    locked = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": PW})
    assert locked.status_code == 429  # even the right password is refused while locked


def test_protected_routes_and_token_types(client, mailer):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=hdr("garbage")).status_code == 400
    uid = register(client).json()["user"]["id"]
    # a verification token must not work as an access token
    assert client.get("/api/v1/auth/me", headers=hdr(make_token(uid, "verify", 5))).status_code == 400


def test_expired_token_rejected(client):
    uid = register(client).json()["user"]["id"]
    old = jwt.encode({"sub": str(uid), "typ": "access", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                     get_settings().jwt_secret, algorithm="HS256")
    assert client.get("/api/v1/auth/me", headers=hdr(old)).status_code == 400


def test_email_verification(client, mailer):
    tok = register(client).json()["access_token"]
    r = client.post("/api/v1/auth/verify-email", json={"token": mailer.last_token()})
    assert r.status_code == 200 and r.json()["is_verified"] is True
    assert client.get("/api/v1/auth/me", headers=hdr(tok)).json()["is_verified"] is True
    assert client.post("/api/v1/auth/verify-email", json={"token": "junk"}).status_code == 400
    # resend is a no-op once verified
    assert client.post("/api/v1/auth/resend-verification", headers=hdr(tok)).status_code == 202
    assert len(mailer.sent) == 1


def test_password_reset_is_single_use_and_does_not_leak(client, mailer):
    register(client)
    mailer.sent.clear()
    known = client.post("/api/v1/auth/forgot-password", json={"email": "a@example.com"})
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.status_code == unknown.status_code == 202 and known.json() == unknown.json()
    assert len(mailer.sent) == 1  # only the real account got an email

    token = mailer.last_token()
    ok = client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "brand-new-pass-2"})
    assert ok.status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "brand-new-pass-2"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": PW}).status_code == 401
    again = client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "another-pass-3"})
    assert again.status_code == 400  # link already used
    # access tokens can't be used to reset
    uid = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "brand-new-pass-2"}).json()["user"]["id"]
    bad = client.post("/api/v1/auth/reset-password", json={"token": make_token(uid, "access", 5), "new_password": "xxxxxxxx1"})
    assert bad.status_code == 400


def test_google_sign_in(client, monkeypatch):
    info = {"email": "G@Example.com", "sub": "g-123", "name": "Gina", "email_verified": True}
    monkeypatch.setattr(auth_routes, "verify_google_token", lambda c: info)
    first = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert first.status_code == 200 and first.json()["user"]["is_verified"] is True
    second = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert second.json()["user"]["id"] == first.json()["user"]["id"]  # same account, not a duplicate


def test_google_links_existing_account_only_if_email_verified(client, monkeypatch):
    register(client, email="g@example.com")
    monkeypatch.setattr(auth_routes, "verify_google_token", lambda c: {"email": "g@example.com", "sub": "s1", "email_verified": False})
    assert client.post("/api/v1/auth/google", json={"credential": "x"}).status_code == 401  # blocks account takeover
    monkeypatch.setattr(auth_routes, "verify_google_token", lambda c: {"email": "g@example.com", "sub": "s1", "email_verified": True})
    assert client.post("/api/v1/auth/google", json={"credential": "x"}).status_code == 200


def test_google_verifier_error_handling(client, monkeypatch):
    from google.auth.exceptions import TransportError
    from google.oauth2 import id_token

    def boom(exc):
        def _raise(*a, **k):
            raise exc
        return _raise

    monkeypatch.setattr(id_token, "verify_oauth2_token", boom(ValueError("Wrong number of segments")))
    assert client.post("/api/v1/auth/google", json={"credential": "junk"}).status_code == 401
    monkeypatch.setattr(id_token, "verify_oauth2_token", boom(TransportError("dns")))
    r = client.post("/api/v1/auth/google", json={"credential": "junk"})
    assert r.status_code == 502 and r.json()["error"] == "upstream_unavailable"  # was an unhandled 500


def test_google_not_configured(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "google_client_id", None)
    r = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert r.status_code == 503 and r.json()["error"] == "provider_not_configured"


def test_delete_account_removes_everything(client, sample_text):
    tok = register(client).json()["access_token"]
    client.post("/api/v1/resume/analyze", files={"file": ("r.txt", sample_text.encode())}, headers=hdr(tok))
    assert client.delete("/api/v1/auth/me", headers=hdr(tok)).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": PW}).status_code == 401
    assert client.get("/api/v1/auth/me", headers=hdr(tok)).status_code == 401  # account gone


def test_multibyte_password_over_72_bytes_is_rejected_cleanly(client):
    # 40 CJK characters = 120 bytes. This used to crash bcrypt and return a bare 500.
    r = register(client, pw="密" * 40)
    assert r.status_code == 422 and "72 bytes" in r.text
    assert register(client, email="ok@example.com", pw="密" * 24).status_code == 201  # 72 bytes exactly is fine
    r = client.post("/api/v1/auth/reset-password", json={"token": "x", "new_password": "密" * 40})
    assert r.status_code == 422


def test_unexpected_errors_return_readable_json(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    def boom(_):
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(auth_routes, "hash_password", boom)
    r = TestClient(app, raise_server_exceptions=False).post(
        "/api/v1/auth/register", json={"email": "x@example.com", "password": "password123"})
    assert r.status_code == 500 and r.json()["error"] == "internal_error"
    assert "backend terminal" in r.json()["message"] and "simulated" not in r.text  # no internals leaked
