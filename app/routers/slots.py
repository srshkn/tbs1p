from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AppError
from app.database import get_session
from app.dependencies import CurrentUser, get_current_user
from app.schemas import ErrorCode, SlotListResponse, SlotOut
from app.services import (
    ensure_slots_for_room_date,
    get_room_or_none,
    list_available_slots,
)

router = APIRouter(prefix="/rooms", tags=["Slots"])


@router.get("/{roomId}/slots/list", response_model=SlotListResponse, tags=["Slots"])
async def list_room_slots(
    room_id: UUID = Path(alias="roomId"),
    target_date: date = Query(alias="date"),
    _: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> SlotListResponse:
    room = await get_room_or_none(session, room_id)
    if room is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.ROOM_NOT_FOUND,
            message="room not found",
        )

    if room.schedules is None:
        return SlotListResponse(slots=[])

    await ensure_slots_for_room_date(
        session,
        room=room,
        target_date=target_date,
    )

    slots = await list_available_slots(
        session,
        room_id=room.id,
        target_date=target_date,
    )
    return SlotListResponse(slots=[SlotOut.model_validate(slot) for slot in slots])
