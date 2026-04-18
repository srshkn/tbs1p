from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core import AppError, decode_access_token
from app.models import UserRole
from app.schemas import ErrorCode

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(slots=True)
class CurrentUser:
    id: UUID
    role: UserRole


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code=ErrorCode.UNAUTHORIZED,
            message="missing or invalid bearer token",
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(str(payload["user_id"]))
        role = UserRole(str(payload["role"]))
        return CurrentUser(id=user_id, role=role)
    except (KeyError, ValueError, jwt.PyJWTError):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code=ErrorCode.UNAUTHORIZED,
            message="invalid or expired token",
        )


async def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if current_user.role != UserRole.admin:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code=ErrorCode.FORBIDDEN,
            message="admin role required",
        )
    return current_user


async def require_user(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if current_user.role != UserRole.user:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code=ErrorCode.FORBIDDEN,
            message="user role required",
        )
    return current_user
