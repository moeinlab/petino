
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from models import User, Pet, Business, Service, WorkingHour, Booking
from routers.bookings import add_booking
from models import BookingIn


@pytest.mark.parametrize("business_type", ["grooming", "vet"])
def test_grooming_vet_overlap_concurrency(
    pg_session_factory,
    clean_pg_db,
    business_type,
):
    # Arrange: create users, pets, business and service
    with pg_session_factory() as session:
        owner = User(
            fullname="Business Owner",
            username="business_owner",
            email="owner@example.com",
            phone="09120000000",
            hashed_password="fake",
            role="owner",
        )

        user1 = User(
            fullname="User One",
            username="user_one",
            email="user1@example.com",
            phone="09120000001",
            hashed_password="fake",
        )

        user2 = User(
            fullname="User Two",
            username="user_two",
            email="user2@example.com",
            phone="09120000002",
            hashed_password="fake",
        )

        session.add_all([owner, user1, user2])
        session.flush()

        pet1 = Pet(
            name="Max",
            species="dog",
            breed="Golden",
            age=3,
            owner_id=user1.id,
        )

        pet2 = Pet(
            name="Luna",
            species="cat",
            breed="Persian",
            age=2,
            owner_id=user2.id,
        )

        session.add_all([pet1, pet2])
        session.flush()

        business = Business(
            business_name="Test Business",
            business_type=business_type,
            address="Tehran",
            phone="09120000003",
            owner_id=owner.id,
            is_verified=True,
            timezone="Asia/Tehran",
        )

        session.add(business)
        session.flush()

        service = Service(
            name="Test Service",
            price=100,
            duration_minutes=60,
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

        user1_id = user1.id
        user2_id = user2.id
        pet1_id = pet1.id
        pet2_id = pet2.id
        service_id = service.id

    barrier = Barrier(2)

    def make_booking(user_id, pet_id):
        with pg_session_factory() as session:
            user = session.get(User, user_id)

            booking_data = BookingIn(
                pet_id=pet_id,
                service_id=service_id,
                start_at=datetime(
                    2026, 12, 21, 10, 0,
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
        future1 = executor.submit(make_booking, user1_id, pet1_id)
        future2 = executor.submit(make_booking, user2_id, pet2_id)

        results = [
            future1.result(),
            future2.result(),
        ]

    # Assert
    assert results.count("success") == 1
    assert results.count(409) == 1

    with pg_session_factory() as session:
        bookings = session.query(Booking).all()
        assert len(bookings) == 1
