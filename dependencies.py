from typing import Annotated
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlmodel import Session, select
from database import get_session
from models import User, UserIn, ServiceIn, Service, Booking, BookingIn, Pet, PetIn, Business
from security import SECRET_KEY, ALGORITHM
import jwt
import time
from datetime import datetime
from sqlalchemy.orm import selectinload 

sessiondp= Annotated[Session, Depends(get_session)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_current_user(
    session: sessiondp,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
    
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None:
        raise credentials_exception
    return user

def get_current_active_user(user: Annotated[User, Depends(get_current_user)]):
    if not(user.is_active == True):
        raise HTTPException(status_code=401)
    return user

def get_current_active_admin(user: Annotated[User, Depends(get_current_active_user)]):
    if not(user.role == "admin"):
        raise HTTPException(status_code=403)
    return user

def get_current_active_provider(user: Annotated[User, Depends(get_current_active_user)]):
    if (user.role != "provider") and (user.role != "admin"):
        raise HTTPException(status_code=403)
    return user

def get_pet_with_access(pet_id: int, session: sessiondp, current_user: User = Depends(get_current_active_user)):
    pet = session.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(404, "pet not found")
    if (current_user.role != "admin") and (pet.owner_id != current_user.id):
        raise HTTPException(403, "Not enough permissions")
    return pet

def get_service_with_access(service_id: int, session: sessiondp, current_user: User = Depends(get_current_active_user)):
    statement = select(Service).where(Service.id == service_id).options(selectinload(Service.business))
    service = session.exec(statement).first()
    if service is None:
        raise HTTPException(404, "service not found")
    if (current_user.role != "admin") and (service.business.owner_id != current_user.id):
        raise HTTPException(403, "Not enough permissions")
    return service

def get_booking_with_access(booking_id: int, session: sessiondp, current_user: User = Depends(get_current_active_user)):
    statement = (
        select(Booking)
        .where(Booking.id == booking_id)
        .options(
            selectinload(Booking.service).selectinload(Service.business),
        )
    )
    booking = session.exec(statement).first()
    if booking is None:
        raise HTTPException(404, "booking not found")
    is_owner = booking.user_id == current_user.id
    is_provider = booking.service.business.owner_id == current_user.id
    is_admin = current_user.role == "admin"
    if not (is_owner or is_provider or is_admin):
        raise HTTPException(403, "Not enough permissions")
    return booking

def get_business_with_access(business_id: int, session: sessiondp, current_user: User = Depends(get_current_active_user)):
    business = session.get(Business, business_id)
    if business is None:
        raise HTTPException(404, "business not found")
    if (current_user.role != "admin") and (business.owner_id != current_user.id):
        raise HTTPException(403, "Not enough permissions")
    return business
