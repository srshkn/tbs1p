from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.schemas import APIModel


class RoomCreate(APIModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    capacity: int | None = Field(default=None, ge=1)


class RoomOut(APIModel):
    id: UUID
    name: str
    description: str | None = None
    capacity: int | None = None
    created_at: datetime | None = None


class RoomResponse(APIModel):
    room: RoomOut


class RoomListResponse(APIModel):
    rooms: list[RoomOut]
