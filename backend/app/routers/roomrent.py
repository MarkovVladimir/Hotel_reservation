from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
)

from .. import database, models, oauth2, schemas

router = APIRouter(tags=["Roomrent"])

# брони в этих статусах занимают номер
ACTIVE_STATUSES = ("pending", "confirmed")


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


def _roomrent_dict(
    roomrent: models.Roomrent,
    room_type_name: str | None = None,
    hotel_name: str | None = None,
    user_email: str | None = None,
):
    data = {
        "id": roomrent.id,
        "user_id": roomrent.user_id,
        "room_type_id": roomrent.room_type_id,
        "from_date": roomrent.from_date,
        "to_date": roomrent.to_date,
        "status": roomrent.status,
        "total_price": roomrent.total_price,
        "created_at": roomrent.created_at,
    }
    if room_type_name is not None:
        data["room_type"] = room_type_name
    if hotel_name is not None:
        data["hotel"] = hotel_name
    if user_email is not None:
        data["user_email"] = user_email
    return data


@router.post("/roomrents", status_code=HTTP_201_CREATED)
async def create_roomrent(
    roomrent_data: schemas.RoomrentCreate,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    room_type = await db.get(models.RoomType, roomrent_data.room_type_id)
    if room_type is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Room type not found")
    if not room_type.is_active:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="This room type is not active"
        )

    from_date = roomrent_data.from_date
    to_date = roomrent_data.to_date
    if from_date >= to_date:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="from_date must be before to_date"
        )
    if from_date < date_type.today():
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="from_date must be today or later"
        )

    # если тип номера заблокирован на эти даты — брони нет
    block = await db.scalar(
        select(models.RoomBlock).where(
            models.RoomBlock.room_type_id == room_type.id,
            models.RoomBlock.from_date < to_date,
            models.RoomBlock.to_date > from_date,
        )
    )
    if block is not None:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="This room type is blocked for these dates",
        )

    # сколько номеров уже занято на пересекающиеся даты
    booked = await db.scalar(
        select(func.count())
        .select_from(models.Roomrent)
        .where(
            models.Roomrent.room_type_id == room_type.id,
            models.Roomrent.status.in_(ACTIVE_STATUSES),
            models.Roomrent.from_date < to_date,
            models.Roomrent.to_date > from_date,
        )
    )
    if booked >= room_type.quantity:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="No available rooms for these dates",
        )

    nights = (to_date - from_date).days
    roomrent = models.Roomrent(
        user_id=current_user.id,
        room_type_id=room_type.id,
        from_date=from_date,
        to_date=to_date,
        status="pending",
        total_price=room_type.price * nights,
    )
    db.add(roomrent)
    await db.commit()
    await db.refresh(roomrent)

    hotel = await db.get(models.Hotel, room_type.hotel_id)
    return _roomrent_dict(roomrent, room_type.name, hotel.name if hotel else None)


@router.get("/users/me/roomrents")
async def get_my_roomrents(
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    rows = (
        await db.execute(
            select(models.Roomrent, models.RoomType.name, models.Hotel.name)
            .join(
                models.RoomType,
                models.RoomType.id == models.Roomrent.room_type_id,
            )
            .join(models.Hotel, models.Hotel.id == models.RoomType.hotel_id)
            .where(models.Roomrent.user_id == current_user.id)
            .order_by(models.Roomrent.from_date.desc())
        )
    ).all()

    return [
        _roomrent_dict(roomrent, room_type_name, hotel_name)
        for roomrent, room_type_name, hotel_name in rows
    ]


@router.patch("/roomrents/{roomrent_id}/cancel")
async def cancel_roomrent(
    roomrent_id: int,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: AsyncSession = Depends(database.get_db),
):
    roomrent = await db.get(models.Roomrent, roomrent_id)
    if roomrent is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Booking not found")
    if roomrent.user_id != current_user.id:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="This is not your booking"
        )
    if roomrent.status == "cancelled":
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="Booking is already cancelled"
        )

    roomrent.status = "cancelled"
    await db.commit()

    return _roomrent_dict(roomrent)


@router.get("/hotels/{hotel_id}/roomrents")
async def get_hotel_roomrents(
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
            select(models.Roomrent, models.RoomType.name, models.User.email)
            .join(
                models.RoomType,
                models.RoomType.id == models.Roomrent.room_type_id,
            )
            .join(models.User, models.User.id == models.Roomrent.user_id)
            .where(models.RoomType.hotel_id == hotel_id)
            .order_by(models.Roomrent.from_date.desc())
        )
    ).all()

    return [
        _roomrent_dict(roomrent, room_type_name, user_email=email)
        for roomrent, room_type_name, email in rows
    ]


@router.patch("/roomrents/{roomrent_id}/status")
async def update_roomrent_status(
    roomrent_id: int,
    status_data: schemas.RoomrentStatusUpdate,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    roomrent = await db.get(models.Roomrent, roomrent_id)
    if roomrent is None:
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Booking not found")

    room_type = await db.get(models.RoomType, roomrent.room_type_id)
    await _require_hotel_link(db, current_admin.id, room_type.hotel_id)

    if roomrent.status == status_data.status:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, detail="Booking already has this status"
        )

    roomrent.status = status_data.status
    await db.commit()

    return _roomrent_dict(roomrent)