"""User management and authentication service (DB-backed)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.auth.rbac import Role
from src.auth.security import AuthError, hash_password, verify_password
from src.config import settings
from src.db.base import session_scope
from src.db.models import User
from src.logger import get_logger

logger = get_logger(__name__)


def get_user_by_email(session: Session, email: str) -> User | None:
    """Return the user with ``email`` or ``None``."""
    return session.scalar(select(User).where(User.email == email.lower()))


def create_user(
    session: Session,
    email: str,
    password: str,
    role: str = Role.VIEWER.value,
    full_name: str = "",
) -> User:
    """Create and persist a new user.

    Raises:
        AuthError: If the email already exists or the role is invalid.
    """
    email = email.lower().strip()
    if get_user_by_email(session, email):
        raise AuthError(f"User '{email}' already exists.")
    try:
        Role(role)
    except ValueError as exc:
        raise AuthError(f"Invalid role '{role}'.") from exc

    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    session.add(user)
    session.flush()
    logger.info("Created user %s (role=%s)", email, role)
    return user


def authenticate_user(session: Session, email: str, password: str) -> User:
    """Validate credentials and return the user, else raise :class:`AuthError`."""
    user = get_user_by_email(session, email)
    if not user or not user.is_active:
        raise AuthError("Invalid email or password.")
    if not verify_password(password, user.hashed_password):
        raise AuthError("Invalid email or password.")
    return user


def ensure_seed_admin() -> None:
    """Create the development seed admin account if no users exist."""
    from src.db.base import init_db

    init_db()
    with session_scope() as session:
        existing = session.scalar(select(User).limit(1))
        if existing is not None:
            return
        create_user(
            session,
            email=settings.seed_admin_email,
            password=settings.seed_admin_password,
            role=Role.ADMIN.value,
            full_name="Seed Admin",
        )
        logger.info("Seeded admin user %s", settings.seed_admin_email)
