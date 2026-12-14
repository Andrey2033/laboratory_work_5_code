"""Проверка записи бронирования через репозитории SQLAlchemy."""

from datetime import datetime

import pytest
from sqlalchemy import select

from app.models import Booking, Room
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room


@pytest.mark.integration
def test_booking_saved_in_database(db_session):
    room = Room(name="Казбек", capacity=8)
    db_session.add(room)
    db_session.flush()
    start = datetime(2026, 1, 1, 10)
    end = datetime(2026, 1, 1, 11)

    booking = book_room(
        room.id, "Анна", start, end,
        RoomRepository(db_session), BookingRepository(db_session),
    )

    # Читаем столбцы из таблицы, чтобы проверить саму запись в базе.
    query = select(
        Booking.room_id, Booking.organizer, Booking.start_time, Booking.end_time
    ).where(Booking.id == booking.id)
    assert db_session.execute(query).one() == (room.id, "Анна", start, end)
