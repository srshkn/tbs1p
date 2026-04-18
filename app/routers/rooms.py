from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AppError
from app.database import get_session
from app.dependencies import CurrentUser, get_current_user, require_admin
from app.models import Room
from app.schemas import ErrorCode, RoomCreate, RoomListResponse, RoomOut, RoomResponse

router = APIRouter(prefix="/rooms", tags=["Rooms"])


@router.get("/list", response_model=RoomListResponse)
async def list_rooms(
    _: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> RoomListResponse:
    rooms = (await session.scalars(select(Room).order_by(Room.name.asc()))).all()
    return RoomListResponse(rooms=[RoomOut.model_validate(room) for room in rooms])


@router.post(
    "/create", response_model=RoomResponse, status_code=status.HTTP_201_CREATED
)
async def create_room(
    payload: RoomCreate,
    _: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> RoomResponse:
    room = Room(
        name=payload.name,
        description=payload.description,
        capacity=payload.capacity,
    )
    session.add(room)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=ErrorCode.INVALID_REQUEST,
            message="room with this name already exists",
        )

    await session.refresh(room)
    return RoomResponse(room=RoomOut.model_validate(room))
