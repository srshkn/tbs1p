from datetime import date, datetime
from uuid import UUID

from app.schemas.schemas import APIModel


class SlotOut(APIModel):
    id: UUID
    room_id: UUID
    start: datetime
    end: datetime


class SlotListResponse(APIModel):
    slots: list[SlotOut]


class SlotsListQuery(APIModel):
    date: date
