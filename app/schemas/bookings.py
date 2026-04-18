from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models import BookingStatus
from app.schemas.schemas import APIModel


class Pagination(APIModel):
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total: int = Field(..., ge=0)


class BookingCreateRequest(APIModel):
    slot_id: UUID
    create_conference_link: bool = False


class Booking(APIModel):
    id: UUID
    slot_id: UUID
    user_id: UUID
    status: BookingStatus
    conference_link: str | None = None
    created_at: datetime | None = None


class BookingResponse(APIModel):
    booking: Booking


class BookingListResponse(APIModel):
    bookings: list[Booking]


class BookingAdminListResponse(APIModel):
    bookings: list[Booking]
    pagination: Pagination


class BookingsListQuery(APIModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
