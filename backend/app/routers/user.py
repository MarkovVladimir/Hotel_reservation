from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_403_FORBIDDEN,
    HTTP_409_CONFLICT,
)

from .. import database, models, oauth2, schemas, utils

router = APIRouter(prefix="/users", tags=["User"])


@router.post("/register", status_code=HTTP_201_CREATED)
async def register_user(
    user_data: schemas.UserRegister,
    db: AsyncSession = Depends(database.get_db),
):
    existing_email = await db.scalar(
        select(models.User).where(models.User.email == user_data.email)
    )
    if existing_email:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT, detail="This email is already in use"
        )

    new_user = models.User(
        name=user_data.name,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=utils.encode(user_data.password),
    )
    db.add(new_user)
    await db.commit()

    return {
        "id": new_user.id,
        "name": new_user.name,
        "email": new_user.email,
        "phone": new_user.phone,
    }


@router.get("/me", response_model=schemas.UserOut)
async def get_user_information(
    current_user: models.User = Depends(oauth2.get_current_user),
):
    return current_user


@router.delete("/me")
async def delete_account(
    confirm: schemas.UserPasswordConfirm,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    if not utils.verify(confirm.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Password is not correct"
        )

    await db.delete(current_user)
    await db.commit()
    return {"status": "success"}


@router.put("/me/password")
async def change_password(
    user_password: schemas.UserPasswordUpdate,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    if not utils.verify(user_password.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Password is not correct"
        )

    if utils.verify(user_password.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=HTTP_409_CONFLICT, detail="This password is already in use"
        )

    current_user.password_hash = utils.encode(user_password.new_password)
    await db.commit()
    return {"status": "success"}


@router.put("/me/email")
async def change_email(
    user_email: schemas.UserEmailUpdate,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    if not utils.verify(user_email.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Password is not correct"
        )

    existing_email = await db.scalar(
        select(models.User).where(models.User.email == user_email.new_email)
    )
    if existing_email:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT, detail="This email is already in use"
        )

    current_user.email = user_email.new_email
    await db.commit()
    return {"status": "success"}


@router.put("/me/phone")
async def change_phone(
    user_phone: schemas.UserPhoneUpdate,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    if not utils.verify(user_phone.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Password is not correct"
        )

    if user_phone.new_phone is not None:
        existing_phone = await db.scalar(
            select(models.User).where(models.User.phone == user_phone.new_phone)
        )
        if existing_phone:
            raise HTTPException(
                status_code=HTTP_409_CONFLICT, detail="This phone is already in use"
            )

    current_user.phone = user_phone.new_phone
    await db.commit()
    return {"status": "success"}