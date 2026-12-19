"""Authentication routes, Argon2 password helpers, and JWT current-user dependency."""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import GroupMember, User
from app.services.otp import (
    consume_invite,
    generate_otp,
    get_user_notifications,
    mark_user_notifications_read,
    send_otp_email,
    send_welcome_email,
    store_otp,
    verify_and_consume_otp,
)
from app.schemas import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserUpdateRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    delta = expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "exp": datetime.now(timezone.utc) + delta,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    settings = get_settings()
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    invite_token: str | None = None,
    db: Session = Depends(get_db),
) -> TokenResponse:
    email = payload.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if invite_token:
        try:
            invite_data = consume_invite(invite_token)
            if invite_data and invite_data.get("group_id"):
                db.add(
                    GroupMember(
                        group_id=int(invite_data["group_id"]),
                        user_id=user.id,
                    )
                )
                db.commit()
        except Exception:
            pass

    try:
        send_welcome_email(user.email, user.name)
    except Exception:
        pass

    return TokenResponse(
        access_token=create_access_token(subject=str(user.id)),
        user=UserResponse.model_validate(user),
    )


@router.get("/notifications", status_code=status.HTTP_200_OK)
def list_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    return {"notifications": get_user_notifications(current_user.id)}


@router.post("/notifications/read-all", status_code=status.HTTP_200_OK)
def read_all_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    mark_user_notifications_read(current_user.id)
    return {"success": True}


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    # Remove user as a member from all groups
    memberships = db.scalars(
        select(GroupMember).where(GroupMember.user_id == current_user.id)
    ).all()
    for m in memberships:
        db.delete(m)

    # Anonymize user record so all past expenses/settlements remain intact
    import time
    current_user.name = "Deleted User"
    current_user.email = f"deleted_{current_user.id}_{int(time.time())}@deleted.local"
    current_user.password_hash = "DELETED"
    current_user.avatar_url = None
    db.commit()
    return {"success": True, "message": "Account deleted"}


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    return TokenResponse(
        access_token=create_access_token(subject=str(user.id)),
        user=UserResponse.model_validate(user),
    )


@router.get("/notifications", status_code=status.HTTP_200_OK)
def list_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    return {"notifications": get_user_notifications(current_user.id)}


@router.post("/notifications/read-all", status_code=status.HTTP_200_OK)
def read_all_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    mark_user_notifications_read(current_user.id)
    return {"success": True}


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    # Remove user as a member from all groups
    memberships = db.scalars(
        select(GroupMember).where(GroupMember.user_id == current_user.id)
    ).all()
    for m in memberships:
        db.delete(m)

    # Anonymize user record so all past expenses/settlements remain intact
    import time
    current_user.name = "Deleted User"
    current_user.email = f"deleted_{current_user.id}_{int(time.time())}@deleted.local"
    current_user.password_hash = "DELETED"
    current_user.avatar_url = None
    db.commit()
    return {"success": True, "message": "Account deleted"}


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


class SendOtpRequest(BaseModel):
    email: EmailStr
    purpose: str = Field(pattern="^(signup|forgot_password|login)$")


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=4, max_length=8)
    purpose: str = Field(pattern="^(signup|forgot_password|login)$")


class LoginOtpRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=4, max_length=8)


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=4, max_length=8)
    new_password: str = Field(min_length=6)


@router.post("/send-otp", status_code=status.HTTP_200_OK)
def send_otp(payload: SendOtpRequest, db: Session = Depends(get_db)) -> dict:
    email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == email))

    if payload.purpose == "signup" and existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    if payload.purpose in ("forgot_password", "login") and existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email",
        )

    otp = generate_otp()
    store_otp(payload.purpose, email, otp)
    sent = send_otp_email(email, otp, payload.purpose)
    return {
        "success": True,
        "message": "OTP sent to your email" if sent else "OTP generated (check email config)",
    }


@router.post("/verify-otp", status_code=status.HTTP_200_OK)
def verify_otp(payload: VerifyOtpRequest) -> dict:
    email = payload.email.lower().strip()
    if not verify_and_consume_otp(payload.purpose, email, payload.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )
    return {"success": True, "message": "Email verified"}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> dict:
    email = payload.email.lower().strip()
    if not verify_and_consume_otp("forgot_password", email, payload.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"success": True, "message": "Password reset successfully"}


@router.post("/login-otp", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login_with_otp(payload: LoginOtpRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.lower().strip()
    if not verify_and_consume_otp("login", email, payload.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return TokenResponse(
        access_token=create_access_token(subject=str(user.id)),
        user=UserResponse.model_validate(user),
    )


@router.get("/notifications", status_code=status.HTTP_200_OK)
def list_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    return {"notifications": get_user_notifications(current_user.id)}


@router.post("/notifications/read-all", status_code=status.HTTP_200_OK)
def read_all_my_notifications(current_user: User = Depends(get_current_user)) -> dict:
    mark_user_notifications_read(current_user.id)
    return {"success": True}


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    # Remove user as a member from all groups
    memberships = db.scalars(
        select(GroupMember).where(GroupMember.user_id == current_user.id)
    ).all()
    for m in memberships:
        db.delete(m)

    # Anonymize user record so all past expenses/settlements remain intact
    import time
    current_user.name = "Deleted User"
    current_user.email = f"deleted_{current_user.id}_{int(time.time())}@deleted.local"
    current_user.password_hash = "DELETED"
    current_user.avatar_url = None
    db.commit()
    return {"success": True, "message": "Account deleted"}


@router.patch("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def update_me(
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    if payload.name is not None:
        current_user.name = payload.name.strip()
    if payload.avatar_url is not None:
        current_user.avatar_url = payload.avatar_url
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)
