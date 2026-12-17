from shutil import rmtree

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_403_FORBIDDEN,
    HTTP_409_CONFLICT,
)

from .. import database, models, oauth2, schemas, utils
from .hotel import UPLOADS_DIR

router = APIRouter(prefix="/admin")


@router.get("/me", response_model=schemas.AdminOut)
async def get_admin_me(
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
):
    return current_admin


@router.post("/register", status_code=HTTP_201_CREATED)
async def register_admin(
    admin_data: schemas.AdminRegister,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    existing_email = await db.scalar(
        select(models.Admin).where(models.Admin.email == admin_data.email)
    )
    if existing_email:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT, detail="This email is already in use"
        )

    new_admin = models.Admin(
        email=admin_data.email,
        password_hash=utils.encode(admin_data.password),
    )
    db.add(new_admin)
    await db.commit()

    return {"id": new_admin.id, "email": new_admin.email}


@router.delete("/me")
async def delete_admin_me(
    confirm: schemas.UserPasswordConfirm,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    if not utils.verify(confirm.current_password, current_admin.password_hash):
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Password is not correct"
        )

    owned_hotels = (
        await db.scalars(
            select(models.Hotel)
            .join(models.AdminHotel, models.AdminHotel.hotel_id == models.Hotel.id)
            .where(
                models.AdminHotel.admin_id == current_admin.id,
                models.AdminHotel.role == "owner",
            )
        )
    ).all()

    for hotel in owned_hotels:
        rt_ids = select(models.RoomType.id).where(models.RoomType.hotel_id == hotel.id)
        await db.execute(delete(models.Roomrent).where(models.Roomrent.room_type_id.in_(rt_ids)))
        await db.execute(delete(models.RoomType).where(models.RoomType.hotel_id == hotel.id))
        await db.execute(
            update(models.AdminLogs)
            .where(models.AdminLogs.hotel_id == hotel.id)
            .values(hotel_id=None)
        )
        await db.delete(hotel)

    await db.delete(current_admin)
    await db.commit()

    for hotel in owned_hotels:
        photo_dir = UPLOADS_DIR / "hotels" / str(hotel.id)
        if photo_dir.exists():
            rmtree(photo_dir)

    return {"status": "success"}