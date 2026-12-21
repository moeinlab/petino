
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlmodel import select

from models import (
    User,
    Pet,
    Business,
    Service,
    WorkingHour,
    WorkingHourInput,
    Booking,
    BookingIn,
)
from routers.bookings import add_booking
from routers.businesses import set_working_hours


def test_working_hours_booking_concurrency(
    pg_session_factory,
    clean_pg_db,
):
    # Arrange: create initial data
    with pg_session_factory() as session:
        owner = User(
            fullname="Business Owner",
            username="business_owner",
            email="owner@example.com",
            phone="09120000000",
            hashed_password="fake",
            role="owner",
        )

        customer = User(
            fullname="Customer",
            username="customer",
            email="customer@example.com",
            phone="09120000001",
            hashed_password="fake",
        )

        session.add_all([owner, customer])
        session.flush()

        pet = Pet(
            name="Max",
            species="dog",
            breed="Golden",
            age=3,
            owner_id=customer.id,
        )
        session.add(pet)
        session.flush()

        business = Business(
            business_name="Test Grooming",
            business_type="grooming",
            address="Tehran",
            phone="09120000002",
            owner_id=owner.id,
            is_verified=True,
            timezone="Asia/Tehran",
        )
        session.add(business)
        session.flush()

        service = Service(
            name="Grooming",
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

        owner_id = owner.id
        customer_id = customer.id
        pet_id = pet.id
        business_id = business.id
        service_id = service.id

    barrier = Barrier(2)

    # Thread 1: update working hours
    def update_working_hours():
        with pg_session_factory() as session:
            owner = session.get(User, owner_id)
            business = session.get(Business, business_id)

            new_hours = [
                WorkingHourInput(
                    weekday=0,
                    open_time=time(9, 0),
                    close_time=time(11, 0),
                )
            ]

            barrier.wait()

            try:
                set_working_hours(
                    new_hours,
                    session,
                    business,
                    owner,
                )
                return "updated"
            except HTTPException as exc:
                session.rollback()
                return exc.status_code

    # Thread 2: create booking at 12:00
    def make_booking():
        with pg_session_factory() as session:
            customer = session.get(User, customer_id)

            booking_data = BookingIn(
                pet_id=pet_id,
                service_id=service_id,
                start_at=datetime(
                    2026, 12, 21, 12, 0,
                    tzinfo=ZoneInfo("Asia/Tehran"),
                ),
            )

            barrier.wait()

            try:
                add_booking(session, booking_data, customer)
                return "booking_created"
            except HTTPException as exc:
                return exc.status_code

    # Act: run both operations concurrently
    with ThreadPoolExecutor(max_workers=2) as executor:
        future1 = executor.submit(update_working_hours)
        future2 = executor.submit(make_booking)

        results = [
            future1.result(),
            future2.result(),
        ]

    # Assert
    assert results.count(409) == 1
    assert results.count("updated") + results.count("booking_created") == 1

    with pg_session_factory() as session:
        working_hour = session.exec(
            select(WorkingHour).where(
                WorkingHour.business_id == business_id,
                WorkingHour.weekday == 0,
            )
        ).first()

        bookings = session.exec(select(Booking)).all()

        if "updated" in results:
            assert working_hour.close_time == time(11, 0)
            assert len(bookings) == 0

        else:
            assert working_hour.close_time == time(17, 0)
            assert len(bookings) == 1
