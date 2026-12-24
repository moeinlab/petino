from typing import Annotated
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import select

from dependencies import (
    get_business_with_access,
    get_current_active_admin,
    get_current_active_provider,
    get_current_active_user,
    sessiondp,
)
from models import Business, BusinessIn, Booking, Service, User, WorkingHour, WorkingHourInput

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/businesses", tags=["businesses"])
ACTIVE_BOOKING_STATUSES = ("pending", "confirmed")


@router.post("/", response_model=Business, status_code=status.HTTP_201_CREATED)
def add_business(session: sessiondp, business_in: BusinessIn, user: Annotated[User, Depends(get_current_active_user)]):
    logger.info("adding business: %s by user: %s", business_in.business_name, user.username)
    if user.role == "provider":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="user already has got a business.")
    try:
        business = Business(
            business_name=business_in.business_name,
            business_type=business_in.business_type,
            timezone=business_in.timezone,
            address=business_in.address,
            phone=business_in.phone,
            description=business_in.description,
            owner_id=user.id,
        )
        session.add(business)
        user.role = "provider"
        session.add(user)
        session.commit()
        session.refresh(user)
        session.refresh(business)
        logger.info("business added: id=%s", business.id)
        return business
    except Exception:
        session.rollback()
        logger.exception("Failed to add business: %s", business_in.model_dump())
        raise


@router.get("/", response_model=list[Business], status_code=status.HTTP_200_OK)
def businesses_list(session: sessiondp, limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    statement = select(Business).offset(offset).limit(limit).order_by(Business.id.desc())
    return session.exec(statement).all()


@router.get("/{business_id}", response_model=Business, status_code=status.HTTP_200_OK)
def get_business(session: sessiondp, business_id: int):
    business = session.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="business is not found.")
    return business


@router.get("/{business_id}/working-hours", response_model=list[WorkingHour])
def get_working_hours(session: sessiondp, business_id: int):
    business = session.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="business is not found.")
    return session.exec(
        select(WorkingHour).where(WorkingHour.business_id == business.id).order_by(WorkingHour.weekday)
    ).all()


@router.put("/{business_id}/working-hours", response_model=list[WorkingHour])
def set_working_hours(
    working_hours: list[WorkingHourInput],
    session: sessiondp,
    business: Business = Depends(get_business_with_access),
    user: User = Depends(get_current_active_provider),
):
    weekdays = [item.weekday for item in working_hours]
    if len(weekdays) != len(set(weekdays)):
        raise HTTPException(status_code=422, detail="Only one working interval is allowed per weekday")

    # Booking creation and working-hour updates both lock the business row.
    business = session.exec(
        select(Business).where(Business.id == business.id).with_for_update().execution_options(populate_existing=True)
    ).first()
    active_bookings = []
    if business.business_type != "boarding":
        active_bookings = session.exec(
            select(Booking)
            .join(Service, Booking.service_id == Service.id)
            .where(
                Service.business_id == business.id,
                Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            )
        ).all()
    new_hours = {item.weekday: item for item in working_hours}

    # Do not allow a schedule change that makes an active appointment fall on a closed day
    # or outside that day's opening interval. Boarding businesses do not use working hours.
    for booking in active_bookings:
        appointment_start = booking.start_at or booking.scheduled_at
        if appointment_start is None:
            continue
        business_timezone = ZoneInfo(business.timezone)
        if appointment_start.tzinfo is not None:
            appointment_start = appointment_start.astimezone(business_timezone).replace(tzinfo=None)
        day_hours = new_hours.get(appointment_start.weekday())
        if day_hours is None:
            raise HTTPException(status_code=409, detail="Cannot close a weekday with an active booking")
        appointment_end = booking.end_at
        if appointment_end is None:
            appointment_end = appointment_start + timedelta(minutes=booking.service.duration_minutes)
        elif appointment_end.tzinfo is not None:
            appointment_end = appointment_end.astimezone(business_timezone).replace(tzinfo=None)
        if appointment_start.date() != appointment_end.date():
            raise HTTPException(status_code=409, detail="Working hours cannot be changed around an overnight booking")
        if appointment_start.time() < day_hours.open_time or appointment_end.time() > day_hours.close_time:
            raise HTTPException(status_code=409, detail="New working hours would invalidate an active booking")
        if business.business_type == "daycare":
            duration = booking.service.duration_minutes
            elapsed_minutes = int(
                (appointment_start - datetime.combine(appointment_start.date(), day_hours.open_time)).total_seconds() // 60
            )
            if elapsed_minutes < 0 or elapsed_minutes % duration != 0:
                raise HTTPException(status_code=409, detail="New working hours would invalidate an active daycare slot")

    try:
        existing = session.exec(select(WorkingHour).where(WorkingHour.business_id == business.id)).all()
        for item in existing:
            session.delete(item)
        session.flush()
        created = [WorkingHour(**item.model_dump(), business_id=business.id) for item in working_hours]
        session.add_all(created)
        session.commit()
        for item in created:
            session.refresh(item)
        return created
    except Exception:
        session.rollback()
        logger.exception("Failed to update working hours for business %s", business.id)
        raise


@router.put("/{business_id}", response_model=Business, status_code=status.HTTP_200_OK)
def update_business(
    session: sessiondp,
    business_in: BusinessIn,
    business: Business = Depends(get_business_with_access),
    user: User = Depends(get_current_active_provider),
):
    logger.info("User %s updating business: %s", user.username, business.id)
    business = session.exec(
        select(Business).where(Business.id == business.id).with_for_update().execution_options(populate_existing=True)
    ).first()
    if session.exec(
        select(Business).where(
            Business.owner_id == business.owner_id,
            Business.id != business.id,
            Business.business_name == business_in.business_name,
        )
    ).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The name is already used.")
    if "timezone" in business_in.model_fields_set and business.timezone != business_in.timezone:
        has_active_booking = session.exec(
            select(Booking.id)
            .join(Service, Booking.service_id == Service.id)
            .where(
                Service.business_id == business.id,
                Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            )
            .limit(1)
        ).first()
        if has_active_booking is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot change business timezone while active bookings exist",
            )
    try:
        business.sqlmodel_update(business_in.model_dump(exclude_unset=True))
        session.add(business)
        session.commit()
        session.refresh(business)
        return business
    except Exception:
        session.rollback()
        logger.exception("Failed to update business %s", business.id)
        raise


@router.patch("/{business_id}/status/{status}", response_model=Business, status_code=status.HTTP_200_OK)
def change_business_status(
    status: bool,
    session: sessiondp,
    business: Business = Depends(get_business_with_access),
    admin: User = Depends(get_current_active_admin),
):
    try:
        business.is_verified = status
        session.add(business)
        session.commit()
        session.refresh(business)
        return business
    except Exception:
        session.rollback()
        logger.exception("Failed to change business status for %s", business.id)
        raise


@router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_business(
    session: sessiondp,
    business: Business = Depends(get_business_with_access),
    user: User = Depends(get_current_active_provider),
):
    try:
        session.delete(business)
        if user.role != "admin":
            user.role = "owner"
            session.add(user)
        session.commit()
        session.refresh(user)
        return None
    except Exception:
        session.rollback()
        logger.exception("Failed to delete business %s", business.id)
        raise
