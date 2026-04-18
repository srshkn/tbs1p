import uuid
from datetime import datetime, time, timedelta, timezone

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.models import (
    Booking,
    BookingStatus,
    Room,
    Schedule,
    Slot,
    User,
    UserRole,
)

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_tables_created(engine):
    async with engine.begin() as conn:
        table_names = await conn.run_sync(
            lambda sync_conn: inspect(sync_conn).get_table_names()
        )

    assert {"users", "rooms", "schedules", "slots", "bookings"} <= set(table_names)


async def test_create_user_with_defaults(db_session):
    user = User(email="ivan@example.com")

    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    assert user.id is not None
    assert user.role == UserRole.user
    assert user.registered_at is not None


async def test_user_email_must_be_unique(db_session):
    db_session.add_all(
        [
            User(email="dup@example.com"),
            User(email="dup@example.com"),
        ]
    )

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


async def test_room_name_must_be_unique(db_session):
    db_session.add_all(
        [
            Room(name="Room A", description="First room", capacity=6),
            Room(name="Room A", description="Duplicate room", capacity=10),
        ]
    )

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


async def test_create_slot_for_room(db_session):
    room = Room(name="Room B", description="Meeting room", capacity=8)
    db_session.add(room)
    await db_session.flush()

    start_at = datetime.now(timezone.utc).replace(microsecond=0)
    end_at = start_at + timedelta(hours=1)

    slot = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=end_at,
    )

    db_session.add(slot)
    await db_session.commit()
    await db_session.refresh(slot)

    assert slot.id is not None
    assert slot.room_id == room.id


async def test_slot_room_start_at_must_be_unique(db_session):
    room = Room(name="Room C", description="Meeting room", capacity=12)
    db_session.add(room)
    await db_session.flush()

    start_at = datetime.now(timezone.utc).replace(microsecond=0)
    end_at = start_at + timedelta(hours=1)

    slot_1 = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=end_at,
    )
    slot_2 = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=end_at + timedelta(minutes=30),
    )

    db_session.add_all([slot_1, slot_2])

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


async def test_create_booking_with_defaults(db_session):
    user = User(email="booker@example.com")
    room = Room(name="Room D", description="For booking", capacity=4)

    db_session.add_all([user, room])
    await db_session.flush()

    start_at = datetime.now(timezone.utc).replace(microsecond=0)
    slot = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=start_at + timedelta(hours=1),
    )
    db_session.add(slot)
    await db_session.flush()

    booking = Booking(
        slot_id=slot.id,
        user_id=user.id,
    )

    db_session.add(booking)
    await db_session.commit()
    await db_session.refresh(booking)

    assert booking.id is not None
    assert booking.status == BookingStatus.active
    assert booking.created_at is not None
    assert booking.cancelled_at is None


async def test_only_one_booking_per_slot(db_session):
    user_1 = User(email="u1@example.com")
    user_2 = User(email="u2@example.com")
    room = Room(name="Room E", description="Single-booking room", capacity=10)

    db_session.add_all([user_1, user_2, room])
    await db_session.flush()

    start_at = datetime.now(timezone.utc).replace(microsecond=0)
    slot = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=start_at + timedelta(hours=1),
    )
    db_session.add(slot)
    await db_session.flush()

    booking_1 = Booking(slot_id=slot.id, user_id=user_1.id)
    db_session.add(booking_1)
    await db_session.commit()

    booking_2 = Booking(slot_id=slot.id, user_id=user_2.id)
    db_session.add(booking_2)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


async def test_booking_requires_existing_user_and_slot(db_session):
    booking = Booking(
        slot_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
    )
    db_session.add(booking)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


async def test_booking_relations_can_be_loaded(db_session):
    user = User(email="rel@example.com")
    room = Room(name="Room F", description="Room with relations", capacity=7)

    db_session.add_all([user, room])
    await db_session.flush()

    start_at = datetime.now(timezone.utc).replace(microsecond=0)
    slot = Slot(
        id=uuid.uuid4(),
        room_id=room.id,
        start_at=start_at,
        end_at=start_at + timedelta(hours=1),
    )
    db_session.add(slot)
    await db_session.flush()

    booking = Booking(slot_id=slot.id, user_id=user.id)
    db_session.add(booking)
    await db_session.commit()

    stmt = (
        select(Booking)
        .options(
            selectinload(Booking.user),
            selectinload(Booking.slot),
        )
        .where(Booking.id == booking.id)
    )
    booking_from_db = (await db_session.scalars(stmt)).one()

    assert booking_from_db.user.email == "rel@example.com"
    assert booking_from_db.slot.id == slot.id


async def test_create_schedule(db_session):
    room = Room(name="Room G", description="Room with schedule", capacity=20)
    db_session.add(room)
    await db_session.flush()

    schedule = Schedule(
        room_id=room.id,
        days_of_week=[1, 2, 3, 4, 5],
        start_time=time(9, 0),
        end_time=time(18, 0),
    )

    db_session.add(schedule)
    await db_session.commit()
    await db_session.refresh(schedule)

    assert schedule.id is not None
    assert schedule.room_id == room.id
    assert schedule.days_of_week == [1, 2, 3, 4, 5]
    assert schedule.start_time == time(9, 0)
    assert schedule.end_time == time(18, 0)
