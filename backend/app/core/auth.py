"""Supabase JWT verification; DEV bypass when enabled."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import User

bearer = HTTPBearer(auto_error=False)


@dataclass
class AuthUser:
    id: uuid.UUID
    email: str | None


def _upsert_user(db: Session, user_id: uuid.UUID, email: str | None) -> User:
    user = db.get(User, user_id)
    if user is None:
        user = User(id=user_id, email=email)
        db.add(user)
        db.commit()
        db.refresh(user)
    elif email and user.email != email:
        user.email = email
        db.commit()
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthUser:
    if settings.dev_auth_bypass and credentials is None:
        uid = uuid.UUID(settings.dev_user_id)
        # shortcut: skip DB when Postgres is down so local demo still works
        try:
            _upsert_user(db, uid, "dev@localhost")
        except Exception:
            pass
        return AuthUser(id=uid, email="dev@localhost")

    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing token")

    if not settings.supabase_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="auth not configured (set SUPABASE_JWT_SECRET or DEV_AUTH_BYPASS)",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
        sub = payload.get("sub")
        if not sub:
            raise HTTPException(status_code=401, detail="invalid token")
        uid = uuid.UUID(sub)
        email = payload.get("email")
        _upsert_user(db, uid, email)
        return AuthUser(id=uid, email=email)
    except (JWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc
