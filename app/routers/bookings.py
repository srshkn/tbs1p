from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AppError
from app.database import get_session
from app.dependencies import CurrentUser, require_admin, require_user
from app.models import Booking as BT
from app.models import BookingStatus, Slot
from app.schemas import (
    Booking,
    BookingAdminListResponse,
    BookingCreateRequest,
    BookingListResponse,
    BookingResponse,
    ErrorCode,
    Pagination,
)
from app.services import count_bookings, make_conference_link, utc_now

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post(
    "/create", response_model=BookingResponse, status_code=status.HTTP_201_CREATED
)
async def create_booking(
    payload: BookingCreateRequest,
    current_user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingResponse:
    slot = await session.get(Slot, payload.slot_id)
    if slot is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.SLOT_NOT_FOUND,
            message="slot not found",
        )

    if slot.start < utc_now():
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=ErrorCode.INVALID_REQUEST,
            message="cannot book a slot in the past",
        )

    booking = BT(
        slot_id=slot.id,
        user_id=current_user.id,
        status=BookingStatus.active,
        conference_link=make_conference_link()
        if payload.create_conference_link
        else None,
    )
    session.add(booking)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code=ErrorCode.SLOT_ALREADY_BOOKED,
            message="slot is already booked",
        )

    await session.refresh(booking)
    return BookingResponse(booking=Booking.model_validate(booking))


@router.get("/list", response_model=BookingAdminListResponse)
async def list_all_bookings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    _: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> BookingAdminListResponse:
    total = await count_bookings(session)

    stmt = (
        select(BT)
        .order_by(BT.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    bookings = (await session.scalars(stmt)).all()

    return BookingAdminListResponse(
        bookings=[Booking.model_validate(item) for item in bookings],
        pagination=Pagination(page=page, page_size=page_size, total=total),
    )


@router.get("/my", response_model=BookingListResponse)
async def my_bookings(
    current_user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingListResponse:
    now = utc_now()

    stmt = (
        select(BT)
        .join(Slot, Slot.id == BT.slot_id)
        .where(
            Booking.user_id == current_user.id,
            Slot.start >= now,
        )
        .order_by(Slot.start.asc(), BT.created_at.desc())
    )
    bookings = (await session.scalars(stmt)).all()
    return BookingListResponse(
        bookings=[Booking.model_validate(item) for item in bookings],
    )


@router.post("/{bookingId}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: UUID = Path(alias="bookingId"),
    current_user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingResponse:
    booking = await session.get(BT, booking_id)
    if booking is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.BOOKING_NOT_FOUND,
            message="booking not found",
        )

    if booking.user_id != current_user.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code=ErrorCode.FORBIDDEN,
            message="cannot cancel another user's booking",
        )

    if booking.status == BookingStatus.cancelled:
        return BookingResponse(booking=Booking.model_validate(booking))

    booking.status = BookingStatus.cancelled
    await session.commit()
    await session.refresh(booking)

    return BookingResponse(booking=Booking.model_validate(booking))
