from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import create_access_token
from app.database import get_session
from app.models import UserRole
from app.schemas import DummyLoginRequest, Token
from app.services import (
    DUMMY_ADMIN_EMAIL,
    DUMMY_ADMIN_ID,
    DUMMY_USER_EMAIL,
    DUMMY_USER_ID,
    ensure_dummy_user,
)

router = APIRouter(tags=["Auth"])


# Получить тестовый JWT по роли
@router.post("/dummyLogin", response_model=Token)
async def dummy_login(
    payload: DummyLoginRequest,
    session: AsyncSession = Depends(get_session),
) -> Token:
    if payload.role == UserRole.admin:
        user = await ensure_dummy_user(
            session,
            user_id=DUMMY_ADMIN_ID,
            email=DUMMY_ADMIN_EMAIL,
            role=UserRole.admin,
        )
    else:
        user = await ensure_dummy_user(
            session,
            user_id=DUMMY_USER_ID,
            email=DUMMY_USER_EMAIL,
            role=UserRole.user,
        )

    token = create_access_token(user_id=user.id, role=user.role.value)
    return Token(token=token)
