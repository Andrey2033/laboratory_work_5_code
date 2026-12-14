"""Проверка правил бронирования без подключения к базе."""

from datetime import datetime

import pytest

from app.models import Booking
from app.service import book_room


def at(hour, minute=0):
    return datetime(2026, 1, 1, hour, minute)


@pytest.mark.unit
def test_book_free_room(room, fake_rooms, fake_bookings):
    booking = book_room(room.id, "Анна", at(10), at(11), fake_rooms, fake_bookings)

    assert fake_bookings.added == [booking]
    assert booking.room_id == room.id
    assert booking.organizer == "Анна"
    assert (booking.start_time, booking.end_time) == (at(10), at(11))


@pytest.mark.unit
def test_missing_room(fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()

    with pytest.raises(LookupError, match="Комната 99 не найдена"):
        book_room(99, "Анна", at(10), at(11), fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.mark.unit
@pytest.mark.parametrize("end", [at(10), at(9)], ids=["zero-length", "reversed"])
def test_invalid_interval(end, room, fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()

    with pytest.raises(ValueError, match="Время начала должно быть раньше"):
        book_room(room.id, "Анна", at(10), end, fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.mark.unit
@pytest.mark.parametrize(
    "start, end, overlaps",
    [
        pytest.param(at(9), at(10), False, id="touch-left"),
        pytest.param(at(11), at(12), False, id="touch-right"),
        pytest.param(at(10, 30), at(11, 30), True, id="overlap-right"),
        pytest.param(at(9, 30), at(10, 30), True, id="overlap-left"),
        pytest.param(at(10), at(11), True, id="identical"),
        pytest.param(at(9), at(12), True, id="contains-existing"),
        pytest.param(at(10, 15), at(10, 45), True, id="inside-existing"),
        pytest.param(at(10), at(10, 30), True, id="same-start"),
        pytest.param(at(10, 30), at(11), True, id="same-end"),
        pytest.param(at(9), at(10, 1), True, id="one-minute-left"),
        pytest.param(at(10, 59), at(12), True, id="one-minute-right"),
        pytest.param(at(9), at(9, 59), False, id="gap-left"),
        pytest.param(at(11, 1), at(12), False, id="gap-right"),
    ],
)
def test_booking_boundaries(start, end, overlaps, room, fake_rooms, fake_bookings):
    existing = Booking(room_id=room.id, organizer="Анна", start_time=at(10), end_time=at(11))
    fake_bookings.add(existing)
    before = fake_bookings.added.copy()

    if overlaps:
        with pytest.raises(ValueError, match="Комната уже забронирована"):
            book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == before
    else:
        booking = book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == [existing, booking]
        assert (booking.start_time, booking.end_time) == (start, end)

    assert (existing.start_time, existing.end_time) == (at(10), at(11))
