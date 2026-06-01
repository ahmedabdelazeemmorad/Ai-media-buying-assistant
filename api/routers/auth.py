"""Authentication & user-management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db, require_permission
from api.schemas import Token, UserCreate, UserOut
from src.auth.rbac import Permission, permissions_for
from src.auth.security import AuthError, create_access_token
from src.auth.service import authenticate_user, create_user
from src.db.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    """Exchange email/password (OAuth2 password flow) for a JWT."""
    try:
        user = authenticate_user(db, form.username, form.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc
    token = create_access_token(user.email, user.role)
    return Token(access_token=token, role=user.role, permissions=permissions_for(user.role))


@router.post("/register", response_model=UserOut, status_code=201)
def register(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.MANAGE_USERS)),
) -> UserOut:
    """Create a new user (admin only)."""
    try:
        user = create_user(
            db, payload.email, payload.password, role=payload.role, full_name=payload.full_name
        )
        db.commit()
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UserOut(
        id=user.id, email=user.email, full_name=user.full_name,
        role=user.role, is_active=user.is_active,
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    """Return the current authenticated user's profile."""
    return UserOut(
        id=user.id, email=user.email, full_name=user.full_name,
        role=user.role, is_active=user.is_active,
    )


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.MANAGE_USERS)),
) -> list[UserOut]:
    """List all users (admin only)."""
    users = db.scalars(select(User)).all()
    return [
        UserOut(id=u.id, email=u.email, full_name=u.full_name, role=u.role, is_active=u.is_active)
        for u in users
    ]
