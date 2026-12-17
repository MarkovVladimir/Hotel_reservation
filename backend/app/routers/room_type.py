from os import makedirs

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select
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

from .. import database, models, oauth2
from .hotel import ALLOWED_PHOTO_TYPES, MAX_PHOTO_SIZE, UPLOADS_DIR

router = APIRouter(tags=["RoomType"])


async def _require_hotel_link(
    db: AsyncSession, admin_id: int, hotel_id: int
) -> None:
    link = await db.scalar(
        select(models.AdminHotel).where(
            models.AdminHotel.hotel_id == hotel_id,
            models.AdminHotel.admin_id == admin_id,
        )
    )
    if link is None:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="You are not assigned to this hotel"
        )


async def _read_photo(photo: UploadFile) -> tuple[bytes, str]:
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
    return photo_data, photo_ext


def _room_type_dict(room_type: models.RoomType, category_name: str | None = None):
    data = {
        "id": room_type.id,
        "hotel_id": room_type.hotel_id,
        "category_id": room_type.category_id,
        "name": room_type.name,
        "description": room_type.description,
        "price": room_type.price,
        "max_guests": room_type.max_guests,
        "quantity": room_type.quantity,
        "is_active": room_type.is_active,
        "photo_url": room_type.photo_url,
    }
    if category_name is not None:
        data["category"] = category_name
    return data


@router.post("/hotels/{hotel_id}/room_types", status_code=HTTP_201_CREATED)
async def create_room_type(
    hotel_id: int,
    name: str = Form(...),
    category_id: int = Form(...),
    price: float = Form(..., gt=0),
    description: str | None = Form(None),
    max_guests: int = Form(1, ge=1),
    quantity: int = Form(1, ge=1),
    is_active: bool = Form(True),
    photo: UploadFile | None = File(None),
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.get(models.Hotel, hotel_id)
    if hotel is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    await _require_hotel_link(db, current_admin.id, hotel_id)

    category = await db.get(models.Category, category_id)
    if category is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Category not found")

    photo_data = None
    photo_ext = None
    if photo is not None:
        photo_data, photo_ext = await _read_photo(photo)

    room_type = models.RoomType(
        hotel_id=hotel_id,
        category_id=category_id,
        name=name,
        description=description,
        price=price,
        max_guests=max_guests,
        quantity=quantity,
        is_active=is_active,
    )
    db.add(room_type)
    await db.flush()  # id нужен для пути к фото

    if photo_data is not None:
        photo_dir = UPLOADS_DIR / "hotels" / str(hotel_id) / "room"
        makedirs(photo_dir, exist_ok=True)
        (photo_dir / f"{room_type.id}.{photo_ext}").write_bytes(photo_data)
        room_type.photo_url = (
            f"/uploads/hotels/{hotel_id}/room/{room_type.id}.{photo_ext}"
        )

    await db.commit()

    return _room_type_dict(room_type)


@router.get("/hotels/{hotel_id}/room_types")
async def get_room_types(
    hotel_id: int,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.get(models.Hotel, hotel_id)
    if hotel is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Hotel not found")

    await _require_hotel_link(db, current_admin.id, hotel_id)

    rows = (
        await db.execute(
            select(models.RoomType, models.Category.name)
            .join(
                models.Category,
                models.Category.id == models.RoomType.category_id,
            )
            .where(models.RoomType.hotel_id == hotel_id)
            .order_by(models.RoomType.id)
        )
    ).all()

    return [_room_type_dict(room_type, category_name) for room_type, category_name in rows]


@router.patch("/room_types/{room_type_id}")
async def update_room_type(
    room_type_id: int,
    name: str | None = Form(None),
    category_id: int | None = Form(None),
    description: str | None = Form(None),
    price: float | None = Form(None, gt=0),
    max_guests: int | None = Form(None, ge=1),
    quantity: int | None = Form(None, ge=1),
    is_active: bool | None = Form(None),
    photo: UploadFile | None = File(None),
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    if (
        name is None
        and category_id is None
        and description is None
        and price is None
        and max_guests is None
        and quantity is None
        and is_active is None
        and photo is None
    ):
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="Nothing to update"
        )

    room_type = await db.get(models.RoomType, room_type_id)
    if room_type is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Room type not found"
        )

    await _require_hotel_link(db, current_admin.id, room_type.hotel_id)

    if category_id is not None:
        category = await db.get(models.Category, category_id)
        if category is None:
            raise HTTPException(
                status_code=HTTP_404_NOT_FOUND, detail="Category not found"
            )

    # фото валидируем до изменений, чтобы не оставить запись на полпути
    photo_data = None
    photo_ext = None
    if photo is not None:
        photo_data, photo_ext = await _read_photo(photo)

    if name is not None:
        room_type.name = name
    if category_id is not None:
        room_type.category_id = category_id
    if description is not None:
        room_type.description = description
    if price is not None:
        room_type.price = price
    if max_guests is not None:
        room_type.max_guests = max_guests
    if quantity is not None:
        room_type.quantity = quantity
    if is_active is not None:
        room_type.is_active = is_active

    if photo_data is not None:
        if room_type.photo_url:
            old_path = UPLOADS_DIR / room_type.photo_url.removeprefix("/uploads/")
            if old_path.exists():
                old_path.unlink()
        photo_dir = UPLOADS_DIR / "hotels" / str(room_type.hotel_id) / "room"
        makedirs(photo_dir, exist_ok=True)
        (photo_dir / f"{room_type.id}.{photo_ext}").write_bytes(photo_data)
        room_type.photo_url = (
            f"/uploads/hotels/{room_type.hotel_id}/room/{room_type.id}.{photo_ext}"
        )

    await db.commit()

    return _room_type_dict(room_type)


@router.delete("/room_types/{room_type_id}")
async def delete_room_type(
    room_type_id: int,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    room_type = await db.get(models.RoomType, room_type_id)
    if room_type is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Room type not found"
        )

    await _require_hotel_link(db, current_admin.id, room_type.hotel_id)

    bookings_count = await db.scalar(
        select(func.count())
        .select_from(models.Roomrent)
        .where(models.Roomrent.room_type_id == room_type_id)
    )
    if bookings_count:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT, detail="This room type has bookings"
        )

    photo_url = room_type.photo_url
    await db.delete(room_type)
    await db.commit()

    # файл фото убираем после успешного удаления из БД
    if photo_url:
        photo_path = UPLOADS_DIR / photo_url.removeprefix("/uploads/")
        if photo_path.exists():
            photo_path.unlink()

    return {"status": "success"}