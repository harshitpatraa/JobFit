from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AuthError
from app.database.session import get_db
from app.models.user import User
from app.utils.security import decode_token

_bearer = HTTPBearer(auto_error=False)


def get_optional_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
                      db: Session = Depends(get_db)) -> User | None:
    """Anonymous use is allowed; a *bad* token is still rejected rather than silently ignored."""
    if creds is None:
        return None
    payload = decode_token(creds.credentials, "access")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise AuthError("Account not found. Please sign in again.")
    return user


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise AuthError("Sign in to use this feature.")
    return user
