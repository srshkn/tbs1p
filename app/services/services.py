import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Sequence
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Booking, BookingStatus, Room, Slot, User, UserRole

UTC = timezone.utc
SLOT_DURATION_MINUTES = 30

DUMMY_ADMIN_ID = UUID("00000000-0000-0000-0000-000000000001")
DUMMY_USER_ID = UUID("00000000-0000-0000-0000-000000000002")
DUMMY_ADMIN_EMAIL = "__dummy_admin__@local.invalid"
DUMMY_USER_EMAIL = "__dummy_user__@local.invalid"


def utc_now() -> datetime:
    return datetime.now(UTC)


def make_conference_link() -> str:
    return f"https://meet.example.com/{uuid.uuid4()}"


async def ensure_dummy_user(
    session: AsyncSession,
    *,
    user_id: UUID,
    email: str,
    role: UserRole,
) -> User:
    user = await session.get(User, user_id)
    if user is not None:
        return user

    user = User(
        id=user_id,
        email=email,
        role=role,
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(select(User).where(User.email == email))
        if existing is not None:
            return existing
        raise

    await session.refresh(user)
    return user


async def get_room_or_none(session: AsyncSession, room_id: UUID) -> Room | None:
    stmt = select(Room).options(selectinload(Room.schedules)).where(Room.id == room_id)
    return await session.scalar(stmt)


async def ensure_slots_for_room_date(
    session: AsyncSession,
    *,
    room: Room,
    target_date: date,
) -> None:
    schedule = room.schedules
    if schedule is None:
        return

    if target_date.isoweekday() not in schedule.days_of_week:
        return

    day_start = datetime.combine(target_date, time.min, tzinfo=UTC)
    day_end = day_start + timedelta(days=1)

    existing_slot = await session.scalar(
        select(Slot.id)
        .where(
            Slot.room_id == room.id,
            Slot.start >= day_start,
            Slot.start < day_end,
        )
        .limit(1)
    )
    if existing_slot is not None:
        return

    current_naive = datetime.combine(target_date, schedule.start_time)
    end_naive = datetime.combine(target_date, schedule.end_time)

    new_slots: list[Slot] = []
    while current_naive + timedelta(minutes=SLOT_DURATION_MINUTES) <= end_naive:
        start_dt = current_naive.replace(tzinfo=UTC)
        end_dt = (current_naive + timedelta(minutes=SLOT_DURATION_MINUTES)).replace(
            tzinfo=UTC
        )
        new_slots.append(
            Slot(
                room_id=room.id,
                start=start_dt,
                end=end_dt,
            )
        )
        current_naive += timedelta(minutes=SLOT_DURATION_MINUTES)

    if not new_slots:
        return

    session.add_all(new_slots)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()


async def list_available_slots(
    session: AsyncSession,
    *,
    room_id: UUID,
    target_date: date,
) -> Sequence[Slot]:
    day_start = datetime.combine(target_date, time.min, tzinfo=UTC)
    day_end = day_start + timedelta(days=1)

    stmt = (
        select(Slot)
        .outerjoin(
            Booking,
            and_(
                Booking.slot_id == Slot.id,
                Booking.status == BookingStatus.active,
            ),
        )
        .where(
            Slot.room_id == room_id,
            Slot.start >= day_start,
            Slot.start < day_end,
            Booking.id.is_(None),
        )
        .order_by(Slot.start.asc())
    )
    result = await session.scalars(stmt)
    return result.all()


async def count_bookings(session: AsyncSession) -> int:
    total = await session.scalar(select(func.count()).select_from(Booking))
    return int(total or 0)
