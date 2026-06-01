"""Shared FastAPI dependencies: DB sessions, auth and RBAC guards."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from src.auth.rbac import Permission, has_permission
from src.auth.security import AuthError, decode_token
from src.db.base import get_session
from src.db.models import User
from src.auth.service import get_user_by_email

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=True)


def get_db() -> Iterator[Session]:
    """Yield a request-scoped database session."""
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from the bearer token."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
    except AuthError:
        raise credentials_exc

    email = payload.get("sub")
    if not email:
        raise credentials_exc
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        raise credentials_exc
    return user


def require_permission(permission: Permission):
    """Return a dependency that enforces ``permission`` for the current user."""

    def _guard(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' lacks permission '{permission.value}'.",
            )
        return user

    return _guard
