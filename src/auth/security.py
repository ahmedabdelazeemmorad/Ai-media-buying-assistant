"""Password hashing and JWT handling using only the Python standard library.

Avoids hard dependencies on ``passlib``/``bcrypt``/``PyJWT`` so authentication
works out of the box. Passwords use PBKDF2-HMAC-SHA256 with a per-password salt;
tokens are HS256 JWTs. If ``PyJWT`` is installed it is used for decoding to
benefit from its battle-tested validation; otherwise the stdlib implementation
is used.

For very high-security production deployments, swap PBKDF2 for bcrypt/argon2.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

from src.config import settings
from src.exceptions import MediaBuyingError

_PBKDF2_ROUNDS = 200_000
_ALGO = "sha256"


class AuthError(MediaBuyingError):
    """Raised on authentication / token failures."""


# ---------------------------------------------------------------------------
# Password hashing (PBKDF2-HMAC-SHA256)
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Hash a password; returns ``pbkdf2$rounds$salt$hash`` (base64 parts)."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(_ALGO, password.encode(), salt, _PBKDF2_ROUNDS)
    return (
        f"pbkdf2${_PBKDF2_ROUNDS}$"
        f"{base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"
    )


def verify_password(password: str, stored: str) -> bool:
    """Verify a password against a stored PBKDF2 hash (constant-time compare)."""
    try:
        scheme, rounds_s, salt_b64, hash_b64 = stored.split("$")
        if scheme != "pbkdf2":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        candidate = hashlib.pbkdf2_hmac(_ALGO, password.encode(), salt, int(rounds_s))
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# JWT (HS256)
# ---------------------------------------------------------------------------
def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(subject: str, role: str, expires_minutes: int | None = None) -> str:
    """Create a signed HS256 JWT for ``subject`` (email) with ``role``."""
    exp_minutes = expires_minutes or settings.access_token_expire_minutes
    now = int(time.time())
    payload = {"sub": subject, "role": role, "iat": now, "exp": now + exp_minutes * 60}

    try:
        import jwt  # PyJWT, if available

        return jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")
    except Exception:  # noqa: BLE001 - stdlib fallback
        header = {"alg": "HS256", "typ": "JWT"}
        segments = [
            _b64url(json.dumps(header, separators=(",", ":")).encode()),
            _b64url(json.dumps(payload, separators=(",", ":")).encode()),
        ]
        signing_input = ".".join(segments).encode()
        signature = hmac.new(
            settings.jwt_secret_key.encode(), signing_input, hashlib.sha256
        ).digest()
        segments.append(_b64url(signature))
        return ".".join(segments)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT; raise :class:`AuthError` if invalid/expired."""
    try:
        import jwt

        try:
            return jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        except Exception as exc:  # noqa: BLE001
            raise AuthError(f"Invalid token: {exc}") from exc
    except ImportError:
        pass  # fall through to stdlib verification

    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
    except ValueError as exc:
        raise AuthError("Malformed token.") from exc

    signing_input = f"{header_b64}.{payload_b64}".encode()
    expected_sig = hmac.new(
        settings.jwt_secret_key.encode(), signing_input, hashlib.sha256
    ).digest()
    if not hmac.compare_digest(expected_sig, _b64url_decode(sig_b64)):
        raise AuthError("Invalid token signature.")

    payload = json.loads(_b64url_decode(payload_b64))
    if payload.get("exp", 0) < int(time.time()):
        raise AuthError("Token has expired.")
    return payload
