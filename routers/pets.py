from fastapi import APIRouter, status, HTTPException, Depends, BackgroundTasks, Query
from typing import Annotated
from sqlmodel import select
from models import User, Pet, PetIn, PetUpdate, NON_NULLABLE_FIELDS
from dependencies import get_current_active_admin, get_current_active_user, sessiondp, get_pet_with_access
from security import get_password_hash
import logging
logger= logging.getLogger(__name__)

router= APIRouter(prefix="/pets", tags=["pets"])

@router.post("/", response_model= Pet, status_code=status.HTTP_201_CREATED )
def add_pet(session: sessiondp, pet_in: PetIn, user: Annotated[User, Depends(get_current_active_user)]):
    logger.info(f"adding pet: {pet_in.name} by user: {user.username}")
    try:
        pet= Pet(name=pet_in.name, species= pet_in.species, breed=pet_in.breed, age=pet_in.age, owner_id=user.id)
        session.add(pet)
        session.commit()
        session.refresh(pet)
        logger.info(f"Pet added: id={pet.id}")
        return pet
    except Exception:
        session.rollback()
        logger.exception(f"Failed to add: {pet_in.model_dump()}")
        raise

@router.get("/", response_model= list[Pet], status_code= status.HTTP_200_OK)
def pets_list(user: Annotated[User, Depends(get_current_active_user)], session: sessiondp, limit: int = Query(10, gt=0, le=100), offset: int = Query(0, ge=0)):
    if user.role == "admin":
        statement = select(Pet).offset(offset).limit(limit).order_by(Pet.id.desc())
    else:
        statement = select(Pet).where(Pet.owner_id == user.id).offset(offset).limit(limit).order_by(Pet.id.desc())
    return session.exec(statement).all()

@router.get("/{pet_id}", response_model= Pet, status_code= status.HTTP_200_OK)
def get_pet(session: sessiondp, pet_id: int, user: Annotated[User, Depends(get_current_active_user)]):
    pet= session.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="pet is not fount.")
    if (pet.owner_id != user.id) and (user.role != "admin"):
        raise HTTPException(403, "Not enough permissions")
    return pet

@router.put("/{pet_id}", response_model= Pet, status_code= status.HTTP_200_OK)
def update_pet(session: sessiondp, pet_in: PetIn, pet: Pet = Depends(get_pet_with_access), user: User= Depends(get_current_active_user)):
    logger.info(f"User {user.username} updating pet: {pet.id}")
    if session.exec(select(Pet).where(Pet.owner_id == pet.owner_id, Pet.id != pet.id, Pet.name == pet_in.name)).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The name is already used.")
    try:
        pet.sqlmodel_update(pet_in.model_dump())
        session.add(pet)
        session.commit()
        session.refresh(pet)
        logger.info(f"pet updated: id={pet.id}, owner={user.username}")
        return pet
    except Exception:
        logger.exception(f"Failed to update pet: {pet.model_dump()} to pet: {pet_in.model_dump()}")
        session.rollback()
        raise

@router.patch("/{pet_id}", response_model=Pet, status_code=status.HTTP_200_OK)
def patch_pet(
    session: sessiondp,
    pet_in: PetUpdate,
    pet: Pet = Depends(get_pet_with_access),
    user: User = Depends(get_current_active_user),
):
    logger.info(f"User {user.username} patching pet: {pet.id}")

    # فقط فیلدهایی که کلاینت واقعاً فرستاده است
    update_data = pet_in.model_dump(exclude_unset=True)
    
    for field in NON_NULLABLE_FIELDS:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Field '{field}' cannot be null.",
            )
    if not update_data:
        # هیچ فیلدی ارسال نشده؛ می‌توانید خطا بدهید یا همان pet را برگردانید
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update.",
        )

    # بررسی یکتایی نام فقط اگر name ارسال شده باشد
    if "name" in update_data:
        existing = session.exec(
            select(Pet).where(
                Pet.owner_id == pet.owner_id,
                Pet.id != pet.id,
                Pet.name == update_data["name"],
            )
        ).first()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The name is already used.",
            )

    try:
        pet.sqlmodel_update(update_data)
        session.add(pet)
        session.commit()
        session.refresh(pet)
        logger.info(f"pet patched: id={pet.id}, owner={user.username}, fields={list(update_data.keys())}")
        return pet
    except Exception:
        logger.exception(f"Failed to patch pet id={pet.id} with data={update_data}")
        session.rollback()
        raise


@router.delete("/{pet_id}", status_code= status.HTTP_204_NO_CONTENT)
def delete_pet(session: sessiondp, pet: Pet= Depends(get_pet_with_access), user: User= Depends(get_current_active_user)):
    logger.info(f"User {user.username} trying to delete pet: id={pet.id}")
    try:
        session.delete(pet)
        session.commit()
        logger.info(f"pet deleted: id={pet.id}, owner={user.username}")
        return None
    except Exception:
        session.rollback()
        logger.exception(f"Failed to delete pet: {pet.model_dump()}")
        raise

