from fastapi import APIRouter, status, HTTPException, Depends, BackgroundTasks, Query
from typing import Annotated
from sqlmodel import select
from models import UserIn, User
from dependencies import get_current_active_admin, get_current_active_user, sessiondp
from security import get_password_hash
import logging
logger= logging.getLogger(__name__)

router= APIRouter(prefix="/users", tags=["users"])

@router.post("/register/", response_model=User, status_code=status.HTTP_201_CREATED )
def register_user(session: sessiondp, user_in: UserIn):
    logger.info(f"Registering user: {user_in.username}")
    if session.exec(select(User).where(User.username == user_in.username)).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already used.")
    if session.exec(select(User).where(User.email == user_in.email)).first() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email is already used.")
    if session.exec(select(User).where(User.phone == user_in.phone)).first() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="phnoe number is already used.")
    try:
        hash_password= get_password_hash(user_in.password)
        user= User(fullname= user_in.fullname, username=user_in.username, hashed_password=hash_password, email=user_in.email, phone=user_in.phone)
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.info(f"User registered: id={user.id}")
        return user
    except Exception:
        session.rollback()
        logger.exception(f'Failed to register: {{fullname: "{user_in.fullname}", username:"{user_in.username}", email:"{user_in.email}", phone:"{user_in.phone}"}}')
        raise

@router.get("/me", response_model=User, status_code=status.HTTP_200_OK)
def user_info(session: sessiondp, user: Annotated[User, Depends(get_current_active_user)]):
    return user

@router.get("/", response_model= list[User], status_code= status.HTTP_200_OK, dependencies=[Depends(get_current_active_admin)])
def users_list(session: sessiondp, limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    statement = select(User).offset(offset).limit(limit).order_by(User.id.desc())
    return session.exec(statement).all()

@router.get("/{user_id}", response_model= User, status_code= status.HTTP_200_OK, dependencies=[Depends(get_current_active_admin)])
def get_user(session: sessiondp, user_id: int):
    user= session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user is not fount.")
    return user

@router.patch("/me/role", response_model= User, status_code=status.HTTP_200_OK)
def provider_role(session: sessiondp, user: User= Depends(get_current_active_user)):
    logger.info(f"User: {user.username} trying to change his role to provider")
    if user.role in ["provider", "admin"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="user is already a provider or admin!")
    try:
        user.role = "provider"
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.info(f"User: {user.username} role changed to provider.")
        return user
    except Exception:
        session.rollback()
        logger.exception(f"Failed to change user: {user.username} role to provider.")
        raise

@router.patch("/me/role/{user_id}", response_model= User, status_code=status.HTTP_200_OK)
def admin_role(session: sessiondp, user_id: int, admin: User = Depends(get_current_active_admin)):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "user not found.")
    logger.info(f"Admin: {admin.username} trying to change user: {user.username} role to admin.")
    if user.role == "admin":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="user is already an admin!")
    try:
        user.role = "admin"
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.info(f"User: {user.username} promoted to admin .")
        return user
    except Exception:
        session.rollback()
        logger.exception(f"Failed to change user: {user.username} role into a provider.")
        raise


@router.patch("/deactivate/{user_id}", response_model= User, status_code=status.HTTP_200_OK)
def deactivate_user(session: sessiondp, user_id: int, admin: User = Depends(get_current_active_admin)):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "user not found.")
    logger.info(f"Admin: {admin.username} trying to deactivate user: {user.username}.")
    if user.id == admin.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you can not deactivate yourself!")
    if user.role == "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you can not deactivate another admin!")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="user is already deactive.")

    try:
        user.is_active = False
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.info(f"User: {user.username} was deactivated.")
        return user
    except Exception:
        session.rollback()
        logger.exception(f"Failed to deactive user: {user.username}.")
        raise