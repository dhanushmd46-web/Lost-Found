"""Secure backend-only initialization script for creating the initial administrator."""

import getpass
import sys

from sqlalchemy import func

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.user import User
from app.schemas.user import validate_password_strength


def initialize_admin(password: str, full_name: str = "David Samson") -> None:
    settings = get_settings()
    if not settings.ADMIN_USERNAME or not settings.ADMIN_EMAIL:
        raise RuntimeError("ADMIN_USERNAME and ADMIN_EMAIL must be configured in environment variables.")

    validate_password_strength(password)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin:
            print(f"Administrator account already exists ({existing_admin.username}). Skipping.")
            return

        existing_username = (
            db.query(User)
            .filter(func.lower(User.username) == settings.ADMIN_USERNAME.strip().lower())
            .first()
        )
        if existing_username:
            raise RuntimeError("Reserved admin username already exists as a non-admin user.")

        admin = User(
            full_name=full_name.strip(),
            username=settings.ADMIN_USERNAME.strip(),
            email=settings.ADMIN_EMAIL.strip().lower(),
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"Initial administrator '{admin.username}' created successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    print("Secure Administrator Initialization")
    pwd = getpass.getpass("Enter administrator password (min 8 chars, letters + numbers): ")
    confirm = getpass.getpass("Confirm administrator password: ")
    if pwd != confirm:
        print("Passwords do not match.", file=sys.stderr)
        sys.exit(1)
    try:
        initialize_admin(pwd)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
