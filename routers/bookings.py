from datetime import timedelta
import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import selectinload
from sqlmodel import select

from dependencies import get_booking_with_access, get_current_user, sessiondp
from models import Booking, BookingIn, Business, Pet, Service, User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/", response_model=Booking, status_code=status.HTTP_201_CREATED)
def add_booking(session: sessiondp, booking_in: BookingIn, user: User = Depends(get_current_user)):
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

    if business_type == "boarding":
        if booking_in.check_in_date is None or booking_in.check_out_date is None:
            raise HTTPException(422, "Boarding bookings require check_in_date and check_out_date")
        if booking_in.check_out_date < booking_in.check_in_date:
            raise HTTPException(422, "check_out_date cannot be earlier than check_in_date")
        if booking_in.start_at is not None or booking_in.scheduled_at is not None:
            raise HTTPException(422, "Boarding bookings use dates, not appointment start times")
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
        booking_values.update(
            start_at=appointment_start,
            end_at=appointment_start + timedelta(minutes=service.duration_minutes),
            # Keep the legacy field populated only when an older client sent it.
            scheduled_at=booking_in.scheduled_at,
        )

    try:
        booking = Booking(**booking_values)
        session.add(booking)
        session.commit()
        session.refresh(booking)
        return booking
    except Exception:
        session.rollback()
        logger.exception("Failed to create booking")
        raise


@router.get("/", response_model=list[Booking])
def bookings_list(
    session: sessiondp,
    user: User = Depends(get_current_user),
    limit: int = Query(10, gt=0, le=100),
    offset: int = Query(0, ge=0),
):
    if user.role == "admin":
        statement = select(Booking).offset(offset).limit(limit).order_by(Booking.id.desc())
    elif user.role == "provider":
        statement = (
            select(Booking)
            .join(Service)
            .join(Business)
            .where(Business.owner_id == user.id)
            .offset(offset)
            .limit(limit)
            .order_by(Booking.id.desc())
        )
    else:
        statement = (
            select(Booking)
            .where(Booking.user_id == user.id)
            .offset(offset)
            .limit(limit)
            .order_by(Booking.id.desc())
        )
    return session.exec(statement).all()


@router.get("/{booking_id}", response_model=Booking)
def get_booking(booking: Booking = Depends(get_booking_with_access)):
    return booking


@router.patch("/{booking_id}/status/{status}", response_model=Booking)
def change_booking_status(
    status: Literal["pending", "confirmed", "done", "cancelled"],
    session: sessiondp,
    booking: Booking = Depends(get_booking_with_access),
    user: User = Depends(get_current_user),
):
    if user.role != "admin" and booking.service.business.owner_id != user.id:
        raise HTTPException(403, "Only business owner or admin can change status")
    try:
        booking.status = status
        session.add(booking)
        session.commit()
        session.refresh(booking)
        return booking
    except Exception:
        session.rollback()
        raise


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(
    session: sessiondp,
    booking: Booking = Depends(get_booking_with_access),
    user: User = Depends(get_current_user),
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
