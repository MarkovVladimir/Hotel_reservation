from fastapi import APIRouter, Depends, HTTPException
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_403_FORBIDDEN

from .. import database, models, oauth2, utils

router = APIRouter(tags=["Authentication"])


@router.post("/login")
async def login_user(
    user_credentials: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(database.get_db),
):

    user = await db.scalar(
        select(models.User).where(models.User.email == user_credentials.username)
    )

    if not user:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Email or Password is wrong"
        )
    if not utils.verify(user_credentials.password, user.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Email or Password is wrong"
        )
    # create token
    # return token

    access_token = oauth2.create_access_token(
        data={"id": user.id, "role": "user"}
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/admin/login")
async def login_admin(
    admin_credentials: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(database.get_db),
):

    admin = await db.scalar(
        select(models.Admin).where(models.Admin.email == admin_credentials.username)
    )

    if not admin:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Email or Password is wrong"
        )
    if not utils.verify(admin_credentials.password, admin.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Email or Password is wrong"
        )
    # create token
    # return token

    access_token = oauth2.create_access_token(
        data={"id": admin.id, "role": "admin"}
    )
    return {"access_token": access_token, "token_type": "bearer"}