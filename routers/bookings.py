from fastapi import APIRouter, status, HTTPException, Depends, BackgroundTasks, Query
from typing import Annotated, Literal
from sqlmodel import select
from models import User, Pet, Service, Booking, BookingIn, Business
from dependencies import get_current_active_admin, get_current_user, get_current_active_provider, sessiondp, get_booking_with_access
from security import get_password_hash
from sqlalchemy.orm import selectinload
import logging
logger= logging.getLogger(__name__)

router= APIRouter(prefix="/bookings", tags=["bookings"])

@router.post("/", response_model=Booking, status_code=201)
def add_booking(session: sessiondp, booking_in: BookingIn, user: User = Depends(get_current_user)):
    pet = session.get(Pet, booking_in.pet_id)
    service = session.exec(select(Service).where(Service.id == booking_in.service_id).options(selectinload(Service.business))).first()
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
    try:
        booking = Booking(
            pet_id=booking_in.pet_id,
            service_id=booking_in.service_id,
            scheduled_at=booking_in.scheduled_at,
            user_id=user.id,
        )
        session.add(booking)
        session.commit()
        session.refresh(booking)
        return booking
    except Exception:
        session.rollback()
        raise

@router.get("/", response_model=list[Booking])
def bookings_list(session: sessiondp, user: User = Depends(get_current_user), limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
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
        statement = select(Booking).where(Booking.user_id == user.id).offset(offset).limit(limit).order_by(Booking.id.desc())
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


@router.delete("/{booking_id}", status_code= status.HTTP_204_NO_CONTENT)
def delete_booking(session: sessiondp, booking: Booking= Depends(get_booking_with_access), user: User= Depends(get_current_user)):
    logger.info(f"User {user.username} trying to delete booking: id={booking.id}")
    try:
        session.delete(booking)
        session.commit()
        logger.info(f"booking deleted: id={booking.id}, owner={user.username}")
        return None
    except Exception:
        session.rollback()
        logger.exception(f"Failed to delete booking: {booking.model_dump()}")
        raise


