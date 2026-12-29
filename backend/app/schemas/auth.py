from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


def _within_bcrypt_limit(v: str) -> str:
    # bcrypt only accepts 72 BYTES; non-English characters take 2-4 bytes each.
    if len(v.encode("utf-8")) > 72:
        raise ValueError("Password is too long (72 bytes max; non-English characters count as 2 to 4 each).")
    return v


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)  # bcrypt ignores bytes past 72
    name: str | None = Field(default=None, max_length=120)

    _pw = field_validator("password")(_within_bcrypt_limit)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=72)


class TokenIn(BaseModel):
    token: str


class EmailIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=72)

    _pw = field_validator("new_password")(_within_bcrypt_limit)


class GoogleIn(BaseModel):
    credential: str  # the ID token from Google Identity Services


class UserOut(BaseModel):
    model_config = {"from_attributes": True}
    id: int
    email: str
    name: str | None
    is_verified: bool
    created_at: datetime


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class Message(BaseModel):
    message: str
