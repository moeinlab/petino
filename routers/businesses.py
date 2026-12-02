from fastapi import APIRouter, status, HTTPException, Depends, BackgroundTasks
from typing import Annotated, Literal
from sqlmodel import select
from ..models import User, Service, Business, BusinessIn
from ..dependencies import get_current_active_admin, get_current_user, sessiondp, get_business_with_access, get_current_active_provider
from ..security import get_password_hash
import logging
logger= logging.getLogger(__name__)

router= APIRouter(prefix="/businesses", tags=["businesses"])

@router.post("/", response_model= Business, status_code=status.HTTP_201_CREATED )
def add_business(session: sessiondp, business_in: BusinessIn, user: Annotated[User, Depends(get_current_user)]):
    logger.info(f"adding business: {business_in.business_name} by user: {user.username}")
    if user.role == "provider":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="user already has got a business.")
    try:
        business= Business(business_name=business_in.business_name, business_type= business_in.business_type, address=business_in.address,
                           phone=business_in.phone, owner_id=user.id)
        session.add(business)
        user.role = "provider"
        session.add(user)
        session.commit()
        session.refresh(business)
        logger.info(f"business added: id={business.id}")
        logger.info(f"User: {user.username} role changed to provider.")
        return business
    except Exception:
        session.rollback()
        logger.exception(f"Failed to add: {business_in.model_dump()}")
        raise

@router.get("/", response_model= list[Business], status_code= status.HTTP_200_OK)
def businesses_list(admin: Annotated[User, Depends(get_current_active_admin)], session: sessiondp, limit=10, offset=0):
    statement = select(Business).offset(offset).limit(limit)
    return session.exec(statement).all()

@router.get("/{business_id}", response_model= Business, status_code= status.HTTP_200_OK)
def get_business(session: sessiondp, business_id: int, user: Annotated[User, Depends(get_current_active_provider)]):
    business= session.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="business is not fount.")
    if (business.owner_id != user.id) and (user.role != "admin"):
        raise HTTPException(403, "Not enough permissions")
    return business

@router.put("/{business_id}", response_model= Business, status_code= status.HTTP_200_OK)
def update_business(session: sessiondp, business_in: BusinessIn, business: Business = Depends(get_business_with_access), user: User= Depends(get_current_active_provider)):
    logger.info(f"User {user.username} updating business: {business.id}")
    if session.exec(select(Business).where(Business.owner_id == business.owner_id, Business.id != business.id, Business.business_name == business_in.business_name)).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The name is already used.")
    try:
        business.sqlmodel_update(business_in.model_dump(exclude_unset=True))
        session.add(business)
        session.commit()
        session.refresh(business)
        logger.info(f"business updated: id={business.id}, owner={user.username}")
        return business
    except Exception:
        logger.exception(f"Failed to update business: {business.model_dump()} to business: {business_in.model_dump()}")
        session.rollback()
        raise

@router.patch("/{business_id}/status/{status}", response_model= Business, status_code=status.HTTP_200_OK)
def change_business_status(status: bool ,session: sessiondp, business: Business= Depends(get_business_with_access), admin: User = Depends(get_current_active_admin)):
    logger.info(f"admin: {admin.username} trying to change business: id={business.id} status.")
    try:
        business.is_verified= status
        session.add(business)
        session.commit()
        session.refresh(business)
        logger.info(f"business changed: id={business.id}, owner={business.user.username}, status={business.is_verified}.")
        return business
    except Exception:
        session.rollback()
        logger.exception(f"Failed to change business: {business.model_dump()} status.")
        raise

@router.delete("/{business_id}", status_code= status.HTTP_204_NO_CONTENT)
def delete_business(session: sessiondp, business: Business= Depends(get_business_with_access), user: User= Depends(get_current_active_provider)):
    logger.info(f"User {user.username} trying to delete business: id={business.id}")
    try:
        session.delete(business)
        if user.role != "admin":
            user.role = "owner"
            session.add(user)
            logger.info(f"User: {user.username} role changed to owner.")
        session.commit()
        logger.info(f"business deleted: id={business.id}, owner={user.username}")
        return None
    except Exception:
        session.rollback()
        logger.exception(f"Failed to delete business: {business.model_dump()}")
        raise

