from os import makedirs
from pathlib import Path
from shutil import rmtree

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_413_CONTENT_TOO_LARGE,
    HTTP_415_UNSUPPORTED_MEDIA_TYPE,
)

from .. import database, models, oauth2, schemas

router = APIRouter(prefix="/hotels", tags=["Hotel"])

UPLOADS_DIR = Path(__file__).resolve().parents[2] / "uploads"
ALLOWED_PHOTO_TYPES = {"image/jpeg": "jpg", "image/png": "png"}
MAX_PHOTO_SIZE = 5 * 1024 * 1024


@router.post("", status_code=HTTP_201_CREATED)
async def create_hotel(
    name: str = Form(...),
    stars: int = Form(..., ge=1, le=5),
    description: str | None = Form(None),
    photo: UploadFile | None = File(None),
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    photo_data = None
    photo_ext = None
    if photo is not None:
        photo_ext = ALLOWED_PHOTO_TYPES.get(photo.content_type or "")
        if photo_ext is None:
            raise HTTPException(
                status_code=HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Photo must be JPEG or PNG",
            )
        photo_data = await photo.read()
        if len(photo_data) > MAX_PHOTO_SIZE:
            raise HTTPException(
                status_code=HTTP_413_CONTENT_TOO_LARGE,
                detail="Photo is too large (max 5 MB)",
            )

    hotel = models.Hotel(name=name, description=description, stars=models.Stars(stars))
    db.add(hotel)
    await db.flush()

    if photo_data is not None:
        photo_dir = UPLOADS_DIR / "hotels" / str(hotel.id)
        makedirs(photo_dir, exist_ok=True)
        (photo_dir / f"main_photo.{photo_ext}").write_bytes(photo_data)
        hotel.main_photo_url = f"/uploads/hotels/{hotel.id}/main_photo.{photo_ext}"

    db.add(
        models.AdminHotel(admin_id=current_admin.id, hotel_id=hotel.id, role="owner")
    )
    await db.commit()

    return {
        "id": hotel.id,
        "name": hotel.name,
        "description": hotel.description,
        "stars": hotel.stars,
        "main_photo_url": hotel.main_photo_url,
    }


@router.post("/{hotel_id}/admins", status_code=HTTP_201_CREATED)
async def assign_admin_to_hotel(
    hotel_id: int,
    admin_data: schemas.HotelAdminAssign,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.scalar(select(models.Hotel).where(models.Hotel.id == hotel_id))
    if hotel is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    link = await db.scalar(
        select(models.AdminHotel).where(
            models.AdminHotel.hotel_id == hotel_id,
            models.AdminHotel.admin_id == current_admin.id,
        )
    )
    if link is None:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="You are not assigned to this hotel"
        )

    target_admin = await db.scalar(
        select(models.Admin).where(models.Admin.email == admin_data.email)
    )
    if target_admin is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Admin not found")

    existing_link = await db.scalar(
        select(models.AdminHotel).where(
            models.AdminHotel.hotel_id == hotel_id,
            models.AdminHotel.admin_id == target_admin.id,
        )
    )
    if existing_link is not None:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="This admin is already assigned to this hotel",
        )

    db.add(models.AdminHotel(admin_id=target_admin.id, hotel_id=hotel_id, role="admin"))
    await db.commit()

    return {
        "hotel_id": hotel_id,
        "admin_id": target_admin.id,
        "email": target_admin.email,
        "role": "admin",
    }


@router.patch("/{hotel_id}")
async def update_hotel(
    hotel_id: int,
    name: str | None = Form(None),
    description: str | None = Form(None),
    stars: int | None = Form(None, ge=1, le=5),
    photo: UploadFile | None = File(None),
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    if name is None and description is None and stars is None and photo is None:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="Nothing to update"
        )

    hotel = await db.scalar(select(models.Hotel).where(models.Hotel.id == hotel_id))
    if hotel is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    link = await db.scalar(
        select(models.AdminHotel).where(
            models.AdminHotel.hotel_id == hotel_id,
            models.AdminHotel.admin_id == current_admin.id,
        )
    )
    if link is None:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="You are not assigned to this hotel"
        )

    photo_data = None
    photo_ext = None
    if photo is not None:
        photo_ext = ALLOWED_PHOTO_TYPES.get(photo.content_type or "")
        if photo_ext is None:
            raise HTTPException(
                status_code=HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Photo must be JPEG or PNG",
            )
        photo_data = await photo.read()
        if len(photo_data) > MAX_PHOTO_SIZE:
            raise HTTPException(
                status_code=HTTP_413_CONTENT_TOO_LARGE,
                detail="Photo is too large (max 5 MB)",
            )

    if name is not None:
        hotel.name = name
    if description is not None:
        hotel.description = description
    if stars is not None:
        hotel.stars = models.Stars(stars)

    if photo_data is not None:
        if hotel.main_photo_url:
            old_path = UPLOADS_DIR / hotel.main_photo_url.removeprefix("/uploads/")
            if old_path.exists():
                old_path.unlink()
        photo_dir = UPLOADS_DIR / "hotels" / str(hotel.id)
        makedirs(photo_dir, exist_ok=True)
        (photo_dir / f"main_photo.{photo_ext}").write_bytes(photo_data)
        hotel.main_photo_url = f"/uploads/hotels/{hotel.id}/main_photo.{photo_ext}"

    await db.commit()

    return {
        "id": hotel.id,
        "name": hotel.name,
        "description": hotel.description,
        "stars": hotel.stars,
        "main_photo_url": hotel.main_photo_url,
    }


@router.delete("/{hotel_id}")
async def delete_hotel(
    hotel_id: int,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.scalar(select(models.Hotel).where(models.Hotel.id == hotel_id))
    if hotel is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    link = await db.scalar(
        select(models.AdminHotel).where(
            models.AdminHotel.hotel_id == hotel_id,
            models.AdminHotel.admin_id == current_admin.id,
        )
    )
    if link is None or link.role != "owner":
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Only the owner can delete this hotel",
        )

    rt_ids = select(models.RoomType.id).where(models.RoomType.hotel_id == hotel_id)
    await db.execute(delete(models.Roomrent).where(models.Roomrent.room_type_id.in_(rt_ids)))
    await db.execute(delete(models.RoomType).where(models.RoomType.hotel_id == hotel_id))
    await db.execute(
        update(models.AdminLogs)
        .where(models.AdminLogs.hotel_id == hotel_id)
        .values(hotel_id=None)
    )
    await db.delete(hotel)
    await db.commit()

    photo_dir = UPLOADS_DIR / "hotels" / str(hotel_id)
    if photo_dir.exists():
        rmtree(photo_dir)

    return {"status": "success"}


@router.get("")
async def get_hotels(
    db: AsyncSession = Depends(database.get_db),
):
    hotels = (
        await db.scalars(select(models.Hotel).order_by(models.Hotel.id))
    ).all()

    return [
        {
            "id": hotel.id,
            "name": hotel.name,
            "stars": hotel.stars,
            "main_photo_url": hotel.main_photo_url,
        }
        for hotel in hotels
    ]


@router.get("/{hotel_id}")
async def get_hotel(
    hotel_id: int,
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.get(models.Hotel, hotel_id)
    if not hotel:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    room_type_rows = (
        await db.execute(
            select(models.RoomType, models.Category.name)
            .join(
                models.Category,
                models.Category.id == models.RoomType.category_id,
            )
            .where(
                models.RoomType.hotel_id == hotel_id,
                models.RoomType.is_active.is_(True),
            )
            .order_by(models.RoomType.id)
        )
    ).all()

    return {
        "id": hotel.id,
        "name": hotel.name,
        "description": hotel.description,
        "stars": hotel.stars,
        "main_photo_url": hotel.main_photo_url,
        "room_types": [
            {
                "id": room_type.id,
                "name": room_type.name,
                "description": room_type.description,
                "price": room_type.price,
                "max_guests": room_type.max_guests,
                "quantity": room_type.quantity,
                "category": category_name,
                "photo_url": room_type.photo_url,
            }
            for room_type, category_name in room_type_rows
        ],
    }