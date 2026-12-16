from fastapi import APIRouter, status, HTTPException, Depends, BackgroundTasks, Query
from typing import Annotated
from sqlmodel import select
from models import User, Pet, Service, ServiceIn, Business
from dependencies import get_current_active_admin, get_current_user, get_current_active_provider, sessiondp, get_service_with_access, get_business_with_access
from security import get_password_hash
import logging
logger= logging.getLogger(__name__)

router= APIRouter(prefix="/services", tags=["services"])

@router.post("/", response_model= Service, status_code=status.HTTP_201_CREATED )
def add_service(session: sessiondp, service_in: ServiceIn, user: Annotated[User, Depends(get_current_active_provider)]):
    logger.info(f"adding service: {service_in.name} by user: {user.username}")
    try:
        service= Service(name=service_in.name, description= service_in.description, price=service_in.price, duration_minutes=service_in.duration_minutes,
                         business_id=user.business_profile.id)
        session.add(service)
        session.commit()
        session.refresh(service)
        logger.info(f"Service added: id={service.id}")
        return service
    except Exception:
        session.rollback()
        logger.exception(f"Failed to add service: {service_in.model_dump()}")
        raise

@router.get("/", response_model=list[Service])
def services_list(session: sessiondp, limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    statement = (
        select(Service)
        .where(Service.is_active == True)
        .offset(offset)
        .limit(limit)
        .order_by(Service.id.desc())
    )
    return session.exec(statement).all()

@router.get("/mine/", response_model=list[Service])
def my_services(session : sessiondp, user: User = Depends(get_current_active_provider), limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    statement = (
        select(Service)
        .join(Business)
        .where(Business.owner_id == user.id)
        .offset(offset)
        .limit(limit)
        .order_by(Service.id.desc())
    )
    return session.exec(statement).all()

@router.get("/{service_id}", response_model= Service, status_code= status.HTTP_200_OK)
def get_service(session: sessiondp, service_id: int):
    service= session.get(Service, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="service is not fount.")
    return service

@router.put("/{service_id}", response_model= Service, status_code= status.HTTP_200_OK)
def update_service(session: sessiondp, service_in: ServiceIn, service: Service = Depends(get_service_with_access), user: User= Depends(get_current_active_provider)):
    logger.info(f"User {user.username} updating service: {service.id}")
    if session.exec(select(Service).join(Business).where(Business.owner_id == service.business.owner_id, Service.id != service.id, Service.name == service_in.name)).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The name is already used.")
    try:
        service.sqlmodel_update(service_in.model_dump(exclude_unset=True))
        session.add(service)
        session.commit()
        session.refresh(service)
        logger.info(f"service updated: id={service.id}, owner={user.username}")
        return service
    except Exception:
        logger.exception(f"Failed to update service: {service.model_dump()} to service: {service_in.model_dump()}")
        session.rollback()
        raise


@router.delete("/{service_id}", status_code= status.HTTP_204_NO_CONTENT)
def delete_service(session: sessiondp, service: Service= Depends(get_service_with_access), user: User= Depends(get_current_active_provider)):
    logger.info(f"User {user.username} trying to delete service: id={service.id}")
    try:
        session.delete(service)
        session.commit()
        logger.info(f"service deleted: id={service.id}, owner={user.username}")
        return None
    except Exception:
        session.rollback()
        logger.exception(f"Failed to delete service: {service.model_dump()}")
        raise