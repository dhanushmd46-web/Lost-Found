import hmac

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas.user import TokenResponse, UserLogin, UserOut, UserProfileUpdate, UserRegister

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests("auth_register", max_requests=10, window_seconds=60))],
)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    """Register a new user or the verified initial administrator account."""
    settings = get_settings()
    submitted_username_lower = payload.username.strip().lower()
    configured_admin_username_lower = settings.ADMIN_USERNAME.strip().lower()
    configured_admin_email_lower = settings.ADMIN_EMAIL.strip().lower()

    is_reserved_admin_username = submitted_username_lower == configured_admin_username_lower

    if is_reserved_admin_username:
        # Prevent duplicate administrator creation once an admin already exists
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The designated administrator account already exists. Duplicate administrator registration is not permitted.",
            )

        if not settings.ADMIN_SETUP_KEY or not configured_admin_email_lower:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator setup is not configured on the server.",
            )

        if not payload.admin_setup_key or not hmac.compare_digest(
            payload.admin_setup_key.strip(), settings.ADMIN_SETUP_KEY.strip()
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing administrator setup key for the reserved administrator username.",
            )

        if payload.email.lower() != configured_admin_email_lower:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email address does not match the authorized administrator email.",
            )

        assigned_role = "admin"
    else:
        # Never trust any role or admin fields from non-admin registrations
        assigned_role = "user"

    # Prevent duplicate username (case-insensitive) or duplicate email
    existing_username = (
        db.query(User).filter(func.lower(User.username) == submitted_username_lower).first()
    )
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this username already exists.",
        )

    existing_email = (
        db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        full_name=payload.full_name,
        username=payload.username,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=assigned_role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(limit_requests("auth_login", max_requests=15, window_seconds=60))],
)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """Authenticate a user by username or email and return a JWT access token."""
    identifier = payload.username_or_email.strip().lower()
    user = (
        db.query(User)
        .filter(or_(func.lower(User.username) == identifier, func.lower(User.email) == identifier))
        .first()
    )

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended or deactivated. Please contact an administrator.",
        )

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserOut)
@router.put("/me", response_model=UserOut)
def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow the authenticated user to update only their own non-privileged profile fields."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name

    if payload.email is not None and payload.email.lower() != current_user.email.lower():
        existing_email = (
            db.query(User)
            .filter(func.lower(User.email) == payload.email.lower(), User.id != current_user.id)
            .first()
        )
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email address is already in use.",
            )
        current_user.email = payload.email.lower()

    db.commit()
    db.refresh(current_user)
    return current_user
