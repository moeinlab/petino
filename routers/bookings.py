from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import selectinload
from sqlmodel import select
from sqlalchemy import func

from dependencies import get_booking_with_access, get_current_active_user, sessiondp
from models import (
    Booking,
    BookingIn,
    BookingListResponse,
    Business,
    Pet,
    Service,
    ServiceDailyCapacity,
    ServiceUnavailableDate,
    User,
    WorkingHour,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bookings", tags=["bookings"])
ACTIVE_BOOKING_STATUSES = ("pending", "confirmed")


def _business_local_datetime(value: datetime, timezone_name: str, require_aware: bool = True) -> datetime:
    """Convert an aware timestamp to the business timezone for calendar/schedule checks."""
    if value.tzinfo is None or value.utcoffset() is None:
        if require_aware:
            raise HTTPException(422, "Appointment datetime must include a timezone offset")
        # SQLite drops timezone metadata for DateTime(timezone=True); persisted values are
        # already represented as the submitted business-local wall time in test databases.
        return value
    return value.astimezone(ZoneInfo(timezone_name)).replace(tzinfo=None)


def _get_working_hour(session, business_id: int, weekday: int) -> WorkingHour:
    working_hour = session.exec(
        select(WorkingHour).where(
            WorkingHour.business_id == business_id,
            WorkingHour.weekday == weekday,
        )
    ).first()
    if working_hour is None:
        raise HTTPException(409, "Business is closed on the selected weekday")
    return working_hour


def _validate_appointment_window(session, service: Service, start_at: datetime, end_at: datetime) -> None:
    start_local = _business_local_datetime(start_at, service.business.timezone, require_aware=False)
    end_local = _business_local_datetime(end_at, service.business.timezone, require_aware=False)
    if start_local.date() != end_local.date():
        raise HTTPException(422, "Appointments cannot extend beyond the business day")

    working_hour = _get_working_hour(session, service.business_id, start_local.weekday())
    if start_local.time() < working_hour.open_time or end_local.time() > working_hour.close_time:
        raise HTTPException(409, "Appointment is outside business working hours")


def _validate_daycare_slot(session, service: Service, start_at: datetime, end_at: datetime) -> None:
    if service.capacity_per_slot is None:
        raise HTTPException(409, "Daycare service must define capacity_per_slot")

    start_local = _business_local_datetime(start_at, service.business.timezone, require_aware=False)
    end_local = _business_local_datetime(end_at, service.business.timezone, require_aware=False)
    if start_local.date() != end_local.date():
        raise HTTPException(422, "Daycare slots cannot extend beyond the business day")

    working_hour = _get_working_hour(session, service.business_id, start_local.weekday())
    opening = datetime.combine(start_local.date(), working_hour.open_time)
    closing = datetime.combine(start_local.date(), working_hour.close_time)
    duration = timedelta(minutes=service.duration_minutes)

    # Slots are generated on demand, back-to-back, from opening time. An incomplete
    # final interval is intentionally omitted.
    valid_slot_starts = set()
    slot_start = opening
    while slot_start + duration <= closing:
        valid_slot_starts.add(slot_start)
        slot_start += duration

    if start_local not in valid_slot_starts or end_local != start_local + duration:
        raise HTTPException(409, "Requested time is not an available daycare slot")

    active_daycare_bookings = session.exec(
        select(Booking).where(
            Booking.service_id == service.id,
            Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            Booking.start_at.is_not(None),
        )
    ).all()
    occupied = [
        booking
        for booking in active_daycare_bookings
        if _business_local_datetime(
            booking.start_at, service.business.timezone, require_aware=False
        ) == start_local
    ]
    if len(occupied) >= service.capacity_per_slot:
        raise HTTPException(409, "Daycare slot is fully booked")


def _validate_no_business_overlap(
    session,
    business_id: int,
    start_at: datetime,
    end_at: datetime,
) -> None:
    existing = session.exec(
        select(Booking)
        .join(Service, Booking.service_id == Service.id)
        .where(
            Service.business_id == business_id,
            Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            (Booking.start_at.is_not(None) | Booking.scheduled_at.is_not(None)),
        )
    ).all()

    timezone_name = session.get(Business, business_id).timezone
    comparable_start = _business_local_datetime(start_at, timezone_name)
    comparable_end = _business_local_datetime(end_at, timezone_name)

    for booking in existing:
        existing_start = booking.start_at or booking.scheduled_at
        existing_end = booking.end_at
        if existing_start is None:
            continue
        if existing_end is None:
            existing_end = existing_start + timedelta(minutes=booking.service.duration_minutes)
        existing_start_value = _business_local_datetime(existing_start, timezone_name, require_aware=False)
        existing_end_value = _business_local_datetime(existing_end, timezone_name, require_aware=False)
        if comparable_start < existing_end_value and comparable_end > existing_start_value:
            raise HTTPException(409, "This business already has an appointment during the requested time")


def _validate_boarding_capacity(session, service: Service, check_in_date, check_out_date) -> None:
    current_date = check_in_date
    while current_date <= check_out_date:
        capacity = session.exec(
            select(ServiceDailyCapacity)
            .where(
                ServiceDailyCapacity.service_id == service.id,
                ServiceDailyCapacity.capacity_date == current_date,
            )
            .with_for_update().execution_options(populate_existing=True)
        ).first()
        if capacity is None:
            raise HTTPException(409, f"Boarding capacity is not configured for {current_date}")

        occupied = session.exec(
            select(Booking.id).where(
                Booking.service_id == service.id,
                Booking.status.in_(ACTIVE_BOOKING_STATUSES),
                Booking.check_in_date <= current_date,
                Booking.check_out_date >= current_date,
            )
        ).all()
        if len(occupied) >= capacity.capacity:
            raise HTTPException(409, f"Boarding is fully booked for {current_date}")
        current_date += timedelta(days=1)


def _lock_business(session, business_id: int) -> Business:
    business = session.exec(
        select(Business).where(Business.id == business_id).with_for_update().execution_options(populate_existing=True)
    ).first()
    if business is None:
        raise HTTPException(404, "business not found")
    return business


@router.post("/", response_model=Booking, status_code=status.HTTP_201_CREATED)
def add_booking(session: sessiondp, booking_in: BookingIn, user: User = Depends(get_current_active_user)):
    pet = session.get(Pet, booking_in.pet_id)
    service = session.exec(
        select(Service)
        .where(Service.id == booking_in.service_id)
        .options(selectinload(Service.business))
    ).first()
    if pet is None:
        raise HTTPException(404, "pet not found")
    if service is None:
        raise HTTPException(404, "service not found")
    if not service.is_active:
        raise HTTPException(400, "Service is not active")
    if not service.business.is_verified:
        raise HTTPException(400, "Business is not verified")
    if pet.owner_id != user.id and user.role != "admin":
        raise HTTPException(403, "Not enough permissions")

    business_type = service.business.business_type
    booking_values = {
        "pet_id": booking_in.pet_id,
        "service_id": booking_in.service_id,
        "user_id": user.id,
    }

    try:
        if business_type == "boarding":
            if booking_in.check_in_date is None or booking_in.check_out_date is None:
                raise HTTPException(422, "Boarding bookings require check_in_date and check_out_date")
            if booking_in.check_out_date < booking_in.check_in_date:
                raise HTTPException(422, "check_out_date cannot be earlier than check_in_date")
            if booking_in.start_at is not None or booking_in.scheduled_at is not None:
                raise HTTPException(422, "Boarding bookings use dates, not appointment start times")
            # All boarding reservations for a service serialize on its row. This is the
            # common lock also used when changing its daily capacity.
            session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
            _validate_boarding_capacity(
                session, service, booking_in.check_in_date, booking_in.check_out_date
            )
            booking_values.update(
                check_in_date=booking_in.check_in_date,
                check_out_date=booking_in.check_out_date,
            )
        else:
            if booking_in.start_at is not None and booking_in.scheduled_at is not None:
                raise HTTPException(422, "Send start_at only; scheduled_at is a legacy field")
            appointment_start = booking_in.start_at or booking_in.scheduled_at
            if appointment_start is None:
                raise HTTPException(422, "Appointment bookings require start_at")
            if booking_in.check_in_date is not None or booking_in.check_out_date is not None:
                raise HTTPException(422, "Only boarding bookings use check-in/check-out dates")

            _business_local_datetime(appointment_start, service.business.timezone)
            appointment_end = appointment_start + timedelta(minutes=service.duration_minutes)
            _lock_business(session, service.business_id)
            _validate_appointment_window(session, service, appointment_start, appointment_end)
            appointment_local_date = _business_local_datetime(
                appointment_start, service.business.timezone, require_aware=False
            ).date()
            unavailable_date = session.exec(
                select(ServiceUnavailableDate.id).where(
                    ServiceUnavailableDate.service_id == service.id,
                    ServiceUnavailableDate.unavailable_date == appointment_local_date,
                )
            ).first()
            if unavailable_date is not None:
                raise HTTPException(409, "This service is unavailable on the selected date")

            if business_type == "daycare":
                # Locking the service serializes bookings competing for the same slot.
                session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
                _validate_daycare_slot(session, service, appointment_start, appointment_end)
            elif business_type in ("grooming", "vet"):
                _validate_no_business_overlap(
                    session, service.business_id, appointment_start, appointment_end
                )
            else:
                raise HTTPException(422, "Unsupported business type")

            booking_values.update(
                start_at=appointment_start,
                end_at=appointment_end,
                scheduled_at=booking_in.scheduled_at,
            )

        booking = Booking(**booking_values)
        session.add(booking)
        session.commit()
        session.refresh(booking)
        return booking
    except HTTPException:
        session.rollback()
        raise
    except Exception:
        session.rollback()
        logger.exception("Failed to create booking")
        raise


@router.get("/", response_model=BookingListResponse)
def bookings_list(
    session: sessiondp,
    user: User = Depends(get_current_active_user),
    limit: int = Query(10, gt=0, le=100),
    offset: int = Query(0, ge=0),
    status: Literal["pending", "confirmed", "done", "cancelled"] | None = None,
):
    if user.role == "admin":
        statement = select(Booking)
    elif user.role == "provider":
        statement = (
            select(Booking)
            .join(Service)
            .join(Business)
            .where(Business.owner_id == user.id)
        )
    else:
        statement = select(Booking).where(Booking.user_id == user.id)

    if status is not None:
        statement = statement.where(Booking.status == status)

    total = session.exec(
        select(func.count()).select_from(statement.subquery())
    ).one()

    paginated_statement = (
        statement
        .order_by(Booking.id.desc())
        .offset(offset)
        .limit(limit)
    )
    items = session.exec(paginated_statement).all()
    return BookingListResponse(total=total, items=items)

@router.get("/{booking_id}", response_model=Booking)
def get_booking(booking: Booking = Depends(get_booking_with_access)):
    return booking


@router.patch("/{booking_id}/status/{status}", response_model=Booking)
def change_booking_status(
    status: Literal["pending", "confirmed", "done", "cancelled"],
    session: sessiondp,
    booking: Booking = Depends(get_booking_with_access),
    user: User = Depends(get_current_active_user),
):
    
    if status != "cancelled" and user.role != "admin" and booking.service.business.owner_id != user.id:
        raise HTTPException(403, "Only business owner or admin can change status")
    try:
        if booking.status not in ACTIVE_BOOKING_STATUSES and status in ACTIVE_BOOKING_STATUSES:
            service = session.get(Service, booking.service_id)
            if service.business.business_type == "boarding":
                # Boarding operations use the service row as their common lock.
                session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
                _validate_boarding_capacity(
                    session, service, booking.check_in_date, booking.check_out_date
                )
            else:
                # Keep the same lock order as booking creation: Business, then Service.
                _lock_business(session, service.business_id)
                if service.business.business_type == "daycare":
                    session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
                appointment_start = booking.start_at or booking.scheduled_at
                appointment_end = booking.end_at or (
                    appointment_start + timedelta(minutes=service.duration_minutes)
                )
                _validate_appointment_window(session, service, appointment_start, appointment_end)
                if service.business.business_type == "daycare":
                    _validate_daycare_slot(session, service, appointment_start, appointment_end)
                else:
                    _validate_no_business_overlap(
                        session, service.business_id, appointment_start, appointment_end
                    )
        booking.status = status
        session.add(booking)
        session.commit()
        session.refresh(booking)
        return booking
    except HTTPException:
        session.rollback()
        raise
    except Exception:
        session.rollback()
        raise


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(
    session: sessiondp,
    booking: Booking = Depends(get_booking_with_access),
    user: User = Depends(get_current_active_user),
):
    logger.info("User %s trying to delete booking: id=%s", user.username, booking.id)
    try:
        session.delete(booking)
        session.commit()
        return None
    except Exception:
        session.rollback()
        logger.exception("Failed to delete booking %s", booking.id)
        raise
