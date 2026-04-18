from uuid import UUID

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AppError
from app.database import get_session
from app.dependencies import CurrentUser, require_admin
from app.models import Schedule as ScheduleRow
from app.schemas import ErrorCode, Schedule, ScheduleCreate, ScheduleResponse
from app.schemas.schedule import parse_hhmm
from app.services import get_room_or_none

router = APIRouter(prefix="/rooms", tags=["Schedules"])


@router.post(
    "/{roomId}/schedule/create",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_schedule(
    payload: ScheduleCreate,
    room_id: UUID = Path(alias="roomId"),
    _: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> ScheduleResponse:
    room = await get_room_or_none(session, room_id)
    if room is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.ROOM_NOT_FOUND,
            message="room not found",
        )

    if len(room.schedules) > 0:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code=ErrorCode.SCHEDULE_EXISTS,
            message="schedule for this room already exists and cannot be changed",
        )

    row = ScheduleRow(
        room_id=room.id,
        days_of_week=sorted(payload.days_of_week),
        start_time=parse_hhmm(payload.start_time),
        end_time=parse_hhmm(payload.end_time),
    )
    session.add(row)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=ErrorCode.INVALID_REQUEST,
            message="invalid schedule payload",
        )

    await session.refresh(row)
    return ScheduleResponse(schedule=Schedule.model_validate(row))
