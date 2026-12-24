import logging
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import select

from dependencies import (
    get_current_active_admin,
    get_current_active_user,
    get_current_active_provider,
    get_service_with_access,
    sessiondp,
)
from models import (
    Booking,
    Business,
    Service,
    ServiceDailyCapacity,
    ServiceDailyCapacityInput,
    ServiceUnavailableDate,
    ServiceIn,
    User,
    WorkingHour,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/services", tags=["services"])
ACTIVE_BOOKING_STATUSES = ("pending", "confirmed")


def validate_capacity_for_business(business_type: str, capacity_per_slot: int | None) -> None:
    if business_type != "daycare" and capacity_per_slot is not None:
        raise HTTPException(status_code=422, detail="capacity_per_slot is only supported for daycare services")


@router.post("/", response_model=Service, status_code=status.HTTP_201_CREATED)
def add_service(
    session: sessiondp,
    service_in: ServiceIn,
    user: Annotated[User, Depends(get_current_active_provider)],
):
    business = user.business_profile
    if business is None:
        raise HTTPException(status_code=400, detail="Provider business profile not found")
    business = session.exec(
        select(Business).where(Business.id == business.id).with_for_update().execution_options(populate_existing=True)
    ).first()
    validate_capacity_for_business(business.business_type, service_in.capacity_per_slot)
    if business.business_type == "daycare" and service_in.capacity_per_slot is None:
        raise HTTPException(status_code=422, detail="Daycare services require capacity_per_slot")
    if business.business_type in ("grooming", "vet", "daycare"):
        has_working_hours = session.exec(
            select(WorkingHour.id).where(WorkingHour.business_id == business.id).limit(1)
        ).first()
        if has_working_hours is None:
            raise HTTPException(
                status_code=409,
                detail="Set business working hours before creating services",
            )
    try:
        service = Service(
            name=service_in.name,
            description=service_in.description,
            price=service_in.price,
            duration_minutes=service_in.duration_minutes,
            capacity_per_slot=service_in.capacity_per_slot,
            business_id=business.id,
        )
        session.add(service)
        session.commit()
        session.refresh(service)
        logger.info("Service added: id=%s", service.id)
        return service
    except Exception:
        session.rollback()
        logger.exception("Failed to add service: %s", service_in.model_dump())
        raise


@router.get("/", response_model=list[Service])
def services_list(session: sessiondp, limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    statement = (
        select(Service)
        .join(Business)
        .where(Service.is_active == True, Business.is_verified == True)
        .offset(offset)
        .limit(limit)
        .order_by(Service.id.desc())
    )

    return session.exec(statement).all()


@router.get("/mine", response_model=list[Service])
def my_services(
    session: sessiondp,
    user: User = Depends(get_current_active_provider),
    limit: int = Query(10, gt=0, le=100),
    offset: int = Query(0, ge=0),
):
    statement = (
        select(Service)
        .join(Business)
        .where(Business.owner_id == user.id)
        .offset(offset)
        .limit(limit)
        .order_by(Service.id.desc())
    )
    return session.exec(statement).all()


@router.get("/{service_id}", response_model=Service, status_code=status.HTTP_200_OK)
def get_service(session: sessiondp, service_id: int):
    service = session.exec(select(Service).join(Business).where(Service.id == service_id, Service.is_active == True, Business.is_verified == True)).first()
    if service is None:
        raise HTTPException(status_code=404, detail="service is not found.")
    return service


@router.put("/{service_id}", response_model=Service, status_code=status.HTTP_200_OK)
def update_service(
    session: sessiondp,
    service_in: ServiceIn,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
):
    session.exec(select(Business).where(Business.id == service.business_id).with_for_update().execution_options(populate_existing=True)).first()
    session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
    if session.exec(
        select(Service)
        .join(Business)
        .where(
            Business.owner_id == service.business.owner_id,
            Service.id != service.id,
            Service.name == service_in.name,
        )
    ).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The name is already used.")

    update_data = service_in.model_dump(exclude_unset=True)
    new_capacity = update_data.get("capacity_per_slot", service.capacity_per_slot)
    validate_capacity_for_business(service.business.business_type, new_capacity)
    if service.business.business_type == "daycare" and new_capacity is None:
        raise HTTPException(status_code=422, detail="Daycare services require capacity_per_slot")
    new_duration = update_data.get("duration_minutes", service.duration_minutes)
    schedule_changed = (
        service.duration_minutes != new_duration
        or service.capacity_per_slot != new_capacity
    )
    if schedule_changed:
        active_booking = session.exec(
            select(Booking.id).where(
                Booking.service_id == service.id,
                Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            ).limit(1)
        ).first()
        if active_booking is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot change service duration or capacity while active bookings exist",
            )

    try:
        service.sqlmodel_update(update_data)
        session.add(service)
        session.commit()
        session.refresh(service)
        return service
    except Exception:
        session.rollback()
        logger.exception("Failed to update service %s", service.id)
        raise


UNAVAILABLE_DATE_BUSINESS_TYPES = ("grooming", "vet", "daycare")


def _lock_service_business(session, service: Service) -> Business:
    business = session.exec(
        select(Business)
        .where(Business.id == service.business_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    return business


@router.put(
    "/{service_id}/unavailable-dates/{unavailable_date}",
    response_model=ServiceUnavailableDate,
    status_code=status.HTTP_200_OK,
)
def set_service_unavailable_date(
    unavailable_date: date,
    session: sessiondp,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
):
    business = _lock_service_business(session, service)
    if business.business_type not in UNAVAILABLE_DATE_BUSINESS_TYPES:
        raise HTTPException(status_code=400, detail="Unavailable dates are not supported for this business type")

    existing = session.exec(
        select(ServiceUnavailableDate).where(
            ServiceUnavailableDate.service_id == service.id,
            ServiceUnavailableDate.unavailable_date == unavailable_date,
        )
    ).first()
    if existing is not None:
        return existing

    active_bookings = session.exec(
        select(Booking).where(
            Booking.service_id == service.id,
            Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            (Booking.start_at.is_not(None) | Booking.scheduled_at.is_not(None)),
        )
    ).all()
    from zoneinfo import ZoneInfo

    for booking in active_bookings:
        appointment_start = booking.start_at or booking.scheduled_at
        if appointment_start is None:
            continue
        if appointment_start.tzinfo is not None and appointment_start.utcoffset() is not None:
            booking_date = appointment_start.astimezone(ZoneInfo(business.timezone)).date()
        else:
            booking_date = appointment_start.date()
        if booking_date == unavailable_date:
            raise HTTPException(
                status_code=409,
                detail="Cannot disable this service on a date with active bookings",
            )

    unavailable = ServiceUnavailableDate(
        service_id=service.id,
        unavailable_date=unavailable_date,
    )
    try:
        session.add(unavailable)
        session.commit()
        session.refresh(unavailable)
        return unavailable
    except Exception:
        session.rollback()
        logger.exception("Failed to disable service %s on %s", service.id, unavailable_date)
        raise


@router.delete(
    "/{service_id}/unavailable-dates/{unavailable_date}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_service_unavailable_date(
    unavailable_date: date,
    session: sessiondp,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
):
    business = _lock_service_business(session, service)
    if business.business_type not in UNAVAILABLE_DATE_BUSINESS_TYPES:
        raise HTTPException(status_code=400, detail="Unavailable dates are not supported for this business type")

    existing = session.exec(
        select(ServiceUnavailableDate).where(
            ServiceUnavailableDate.service_id == service.id,
            ServiceUnavailableDate.unavailable_date == unavailable_date,
        )
    ).first()
    if existing is None:
        raise HTTPException(status_code=404, detail="Unavailable date not found")

    try:
        session.delete(existing)
        session.commit()
        return None
    except Exception:
        session.rollback()
        logger.exception("Failed to enable service %s on %s", service.id, unavailable_date)
        raise


@router.get("/{service_id}/daily-capacities", response_model=list[ServiceDailyCapacity])
def list_daily_capacities(
    session: sessiondp,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
    from_date: date | None = None,
    to_date: date | None = None,
):
    if service.business.business_type != "boarding":
        raise HTTPException(status_code=400, detail="Daily capacities are only available for boarding services")
    statement = select(ServiceDailyCapacity).where(ServiceDailyCapacity.service_id == service.id)
    if from_date is not None:
        statement = statement.where(ServiceDailyCapacity.capacity_date >= from_date)
    if to_date is not None:
        statement = statement.where(ServiceDailyCapacity.capacity_date <= to_date)
    return session.exec(statement.order_by(ServiceDailyCapacity.capacity_date)).all()


@router.put("/{service_id}/daily-capacities/{capacity_date}", response_model=ServiceDailyCapacity)
def set_daily_capacity(
    capacity_date: date,
    capacity_in: ServiceDailyCapacityInput,
    session: sessiondp,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
):
    if service.business.business_type != "boarding":
        raise HTTPException(status_code=400, detail="Daily capacities are only available for boarding services")

    # The service row is the shared serialization point for boarding bookings and
    # capacity changes, preventing a booking from racing a capacity reduction.
    session.exec(select(Service).where(Service.id == service.id).with_for_update().execution_options(populate_existing=True)).first()
    existing = session.exec(
        select(ServiceDailyCapacity).where(
            ServiceDailyCapacity.service_id == service.id,
            ServiceDailyCapacity.capacity_date == capacity_date,
        )
    ).first()
    active_bookings = session.exec(
        select(Booking)
        .where(
            Booking.service_id == service.id,
            Booking.status.in_(ACTIVE_BOOKING_STATUSES),
            Booking.check_in_date <= capacity_date,
            Booking.check_out_date >= capacity_date,
        )
    ).all()
    if capacity_in.capacity < len(active_bookings):
        raise HTTPException(status_code=409, detail="Capacity cannot be lower than the number of active bookings")

    try:
        if existing is None:
            existing = ServiceDailyCapacity(
                service_id=service.id,
                capacity_date=capacity_date,
                capacity=capacity_in.capacity,
            )
        else:
            existing.capacity = capacity_in.capacity
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing
    except Exception:
        session.rollback()
        logger.exception("Failed to set daily capacity for service %s on %s", service.id, capacity_date)
        raise


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    session: sessiondp,
    service: Service = Depends(get_service_with_access),
    user: User = Depends(get_current_active_provider),
):
    try:
        session.delete(service)
        session.commit()
        logger.info("service deleted: id=%s, owner=%s", service.id, user.username)
        return None
    except Exception:
        session.rollback()
        logger.exception("Failed to delete service %s", service.id)
        raise
