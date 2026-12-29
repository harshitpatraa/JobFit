import logging
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AuthError, EmailTaken, InvalidToken, ProviderNotConfigured, UpstreamUnavailable
from app.database.session import get_db
from app.middleware.ratelimit import forgot_limiter, login_limiter
from app.models.user import User
from app.schemas.auth import AuthOut, EmailIn, GoogleIn, LoginIn, Message, RegisterIn, ResetIn, TokenIn, UserOut
from app.services.mailer import Mailer, get_mailer, reset_email, verification_email
from app.utils.security import decode_token, fingerprint, hash_password, make_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger(__name__)

VERIFY_MIN, RESET_MIN = 24 * 60, 30


def _auth_out(user: User) -> AuthOut:
    s = get_settings()
    return AuthOut(access_token=make_token(user.id, "access", s.access_token_minutes), user=UserOut.model_validate(user))


def _by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def _send_verification(mailer: Mailer, user: User) -> None:
    link = f"{get_settings().frontend_url}/verify?token={quote(make_token(user.id, 'verify', VERIFY_MIN))}"
    mailer.send(user.email, *verification_email(link))


def verify_google_token(credential: str) -> dict:
    """Validate a Google ID token (signature, audience, expiry). Isolated so tests can stub it."""
    from google.auth.exceptions import TransportError
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token

    cid = get_settings().google_client_id
    if not cid:
        raise ProviderNotConfigured("Google sign-in is not configured on this server.")
    try:
        return id_token.verify_oauth2_token(credential, g_requests.Request(), cid)
    except TransportError as exc:  # Google's certificate endpoint unreachable: not the user's fault
        log.warning("google certs unreachable: %s", exc)
        raise UpstreamUnavailable("Couldn't reach Google to verify your sign-in. Please try again.") from exc
    except ValueError as exc:
        raise AuthError("Google sign-in failed. Please try again.") from exc


@router.post("/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, tasks: BackgroundTasks, db: Session = Depends(get_db), mailer: Mailer = Depends(get_mailer)):
    user = User(email=body.email.lower(), name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise EmailTaken("An account with this email already exists.")
    tasks.add_task(_send_verification, mailer, user)
    return _auth_out(user)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    key = f"{request.client.host if request.client else '?'}:{body.email.lower()}"
    login_limiter.check(key)
    user = _by_email(db, body.email)
    if not verify_password(body.password, user.password_hash if user else None):
        login_limiter.record(key)
        raise AuthError("Incorrect email or password.")  # same message whether or not the email exists
    login_limiter.reset(key)
    return _auth_out(user)


@router.post("/google", response_model=AuthOut)
async def google(body: GoogleIn, db: Session = Depends(get_db)):
    info = await run_in_threadpool(verify_google_token, body.credential)
    email, sub = info["email"].lower(), info["sub"]
    user = db.scalar(select(User).where(User.google_sub == sub)) or _by_email(db, email)
    if user is None:
        user = User(email=email, name=info.get("name"), google_sub=sub, is_verified=bool(info.get("email_verified")))
        db.add(user)
    else:  # link Google to an existing email account only when Google vouches for that email
        if not info.get("email_verified"):
            raise AuthError("Google could not confirm this email address.")
        user.google_sub, user.is_verified = sub, True
    db.commit()
    return _auth_out(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.delete("/me", response_model=Message, summary="Delete the account and all saved analyses")
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(user)
    db.commit()
    return Message(message="Your account and all saved data were deleted.")


@router.post("/verify-email", response_model=UserOut)
def verify_email(body: TokenIn, db: Session = Depends(get_db)):
    user = db.get(User, int(decode_token(body.token, "verify")["sub"]))
    if user is None:
        raise InvalidToken("This link or token is invalid or has expired.")
    user.is_verified = True
    db.commit()
    return user


@router.post("/resend-verification", response_model=Message, status_code=202)
def resend_verification(tasks: BackgroundTasks, user: User = Depends(get_current_user), mailer: Mailer = Depends(get_mailer)):
    if not user.is_verified:
        tasks.add_task(_send_verification, mailer, user)
    return Message(message="If your email is not yet verified, a new link is on its way.")


@router.post("/forgot-password", response_model=Message, status_code=202)
def forgot_password(body: EmailIn, request: Request, tasks: BackgroundTasks,
                    db: Session = Depends(get_db), mailer: Mailer = Depends(get_mailer)):
    key = request.client.host if request.client else "?"
    forgot_limiter.check(key)
    forgot_limiter.record(key)
    user = _by_email(db, body.email)
    if user:
        token = make_token(user.id, "reset", RESET_MIN, ph=fingerprint(user.password_hash))
        tasks.add_task(mailer.send, user.email, *reset_email(f"{get_settings().frontend_url}/reset?token={quote(token)}"))
    # Identical response either way, so this endpoint can't be used to discover who has an account.
    return Message(message="If an account exists for that email, a reset link has been sent.")


@router.post("/reset-password", response_model=Message)
def reset_password(body: ResetIn, db: Session = Depends(get_db)):
    payload = decode_token(body.token, "reset")
    user = db.get(User, int(payload["sub"]))
    if user is None or payload.get("ph") != fingerprint(user.password_hash):  # already used or password changed
        raise InvalidToken("This link or token is invalid or has expired.")
    user.password_hash = hash_password(body.new_password)
    user.is_verified = True  # receiving the link proves control of the mailbox
    db.commit()
    return Message(message="Password updated. You can sign in now.")
