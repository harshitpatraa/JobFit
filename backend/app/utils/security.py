import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.errors import InvalidToken

ALGO = "HS256"
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str | None) -> bool:
    """Always runs one bcrypt check, so unknown emails take as long as wrong passwords."""
    try:
        ok = bcrypt.checkpw(password.encode(), (hashed or _DUMMY_HASH).encode())
    except ValueError:
        return False
    return ok and hashed is not None


def fingerprint(password_hash: str | None) -> str:
    """Short digest of the current password hash; embedding it makes reset links single-use."""
    return hashlib.sha256((password_hash or "").encode()).hexdigest()[:16]


def make_token(user_id: int, typ: str, minutes: int, **extra: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "typ": typ, "iat": now, "exp": now + timedelta(minutes=minutes), **extra}
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGO)


def decode_token(token: str, typ: str) -> dict:
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGO], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError as exc:
        raise InvalidToken("This link or token is invalid or has expired.") from exc
    if payload.get("typ") != typ:  # an access token must never work as a reset token, etc.
        raise InvalidToken("This link or token is invalid or has expired.")
    return payload
