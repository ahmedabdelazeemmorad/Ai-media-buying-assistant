"""Tests for authentication, JWT and RBAC."""

from __future__ import annotations

import pytest

from src.auth.rbac import Permission, Role, has_permission, permissions_for
from src.auth.security import (
    AuthError,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("Sup3rSecret!")
    assert h.startswith("pbkdf2$")
    assert verify_password("Sup3rSecret!", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    token = create_access_token("user@example.com", "analyst")
    payload = decode_token(token)
    assert payload["sub"] == "user@example.com"
    assert payload["role"] == "analyst"


def test_jwt_tampered_signature_rejected():
    token = create_access_token("user@example.com", "admin")
    tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
    with pytest.raises(AuthError):
        decode_token(tampered)


def test_expired_token_rejected():
    token = create_access_token("u@e.com", "viewer", expires_minutes=-1)
    with pytest.raises(AuthError):
        decode_token(token)


def test_rbac_matrix():
    assert has_permission(Role.ADMIN, Permission.MANAGE_USERS)
    assert has_permission(Role.ANALYST, Permission.RUN_PREDICTION)
    assert not has_permission(Role.ANALYST, Permission.MANAGE_USERS)
    assert not has_permission(Role.VIEWER, Permission.RUN_PREDICTION)
    assert has_permission(Role.VIEWER, Permission.VIEW_DASHBOARD)


def test_permissions_for_unknown_role():
    assert permissions_for("nonsense") == []


def test_create_and_authenticate_user(isolated_db):
    from src.auth.security import AuthError as AE
    from src.auth.service import authenticate_user, create_user
    from src.db.base import session_scope

    with session_scope() as s:
        create_user(s, "analyst@example.com", "password1", role="analyst")
    with session_scope() as s:
        user = authenticate_user(s, "analyst@example.com", "password1")
        assert user.role == "analyst"
    with session_scope() as s, pytest.raises(AE):
        authenticate_user(s, "analyst@example.com", "badpass")
