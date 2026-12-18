from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from models import User, Pet, Business, Service, WorkingHour, BookingIn, Booking
from routers.bookings import add_booking


def test_daycare_last_slot_concurrency(
    pg_session_factory,
    clean_pg_db,
):
    # Arrange: create initial data
    with pg_session_factory() as session:
        user = User(
            fullname="Test User",
            username="testuser",
            email="test@example.com",
            phone="09120000000",
            hashed_password="fake",
            role="owner",
        )
        session.add(user)
        session.flush()

        pet = Pet(
            name="Max",
            species="dog",
            breed="Golden",
            age=3,
            owner_id=user.id,
        )
        session.add(pet)
        session.flush()

        business = Business(
            business_name="Test Daycare",
            business_type="daycare",
            address="Tehran",
            phone="09120000001",
            owner_id=user.id,
            is_verified=True,
            timezone="Asia/Tehran",
        )
        session.add(business)
        session.flush()

        service = Service(
            name="Daycare",
            price=100,
            duration_minutes=120,
            capacity_per_slot=1,
            business_id=business.id,
        )
        session.add(service)

        session.add(
            WorkingHour(
                weekday=0,
                open_time=time(9, 0),
                close_time=time(17, 0),
                business_id=business.id,
            )
        )

        session.commit()

        user_id = user.id
        pet_id = pet.id
        service_id = service.id

    # Both threads start booking at nearly the same time.
    barrier = Barrier(2)

    def make_booking():
        with pg_session_factory() as session:
            user = session.get(User, user_id)

            booking_data = BookingIn(
                pet_id=pet_id,
                service_id=service_id,
                start_at=datetime(
                    2026, 12, 21, 9, 0,
                    tzinfo=ZoneInfo("Asia/Tehran"),
                ),
            )

            barrier.wait()

            try:
                add_booking(session, booking_data, user)
                return "success"
            except HTTPException as exc:
                return exc.status_code

    # Act: run both bookings concurrently
    with ThreadPoolExecutor(max_workers=2) as executor:
        future1 = executor.submit(make_booking)
        future2 = executor.submit(make_booking)

        results = [
            future1.result(),
            future2.result()
        ]

    # Assert: only one booking must succeed
    assert results.count("success") == 1
    assert results.count(409) == 1

    with pg_session_factory() as session:
        bookings = session.query(Booking).all()
        assert len(bookings) == 1
