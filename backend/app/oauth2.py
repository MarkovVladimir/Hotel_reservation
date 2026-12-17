
import datetime
from os import getenv

import jwt
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_403_FORBIDDEN

from . import database, models, schemas


SECRET_KEY = getenv("secret_key_oauth")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 90

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")


def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str):
    credentials_exception = HTTPException(
        status_code=HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        token_data = schemas.TokenData(
            id=payload.get("id"),
            role=payload.get("role")
        )

        return token_data

    except (InvalidTokenError, ValidationError, ValueError, TypeError):
        raise credentials_exception


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(database.get_db)
):
    token_data = verify_access_token(token)

    if token_data.role != "user":
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="User access required"
        )

    user = await db.scalar(
        select(models.User).where(
            models.User.id == token_data.id
        )
    )

    if user is None:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    return user


async def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(database.get_db)
):
    token_data = verify_access_token(token)

    if token_data.role != "admin":
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    admin = await db.scalar(
        select(models.Admin).where(
            models.Admin.id == token_data.id
        )
    )

    if admin is None:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail="Admin not found"
        )

    return admin
