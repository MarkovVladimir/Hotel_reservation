from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
)

from .. import database, models, oauth2, schemas
from .room_type import _require_hotel_link
from .roomrent import ACTIVE_STATUSES

router = APIRouter(tags=["RoomBlock"])


def _block_dict(block: models.RoomBlock, room_type_name: str) -> dict:
    return {
        "id": block.id,
        "room_type_id": block.room_type_id,
        "room_type_name": room_type_name,
        "from_date": block.from_date,
        "to_date": block.to_date,
        "reason": block.reason,
    }


@router.get("/hotels/{hotel_id}/room_blocks")
async def list_room_blocks(
    hotel_id: int,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.get(models.Hotel, hotel_id)
    if hotel is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Hotel not found"
        )
    await _require_hotel_link(db, current_admin.id, hotel_id)

    rows = (
        await db.execute(
            select(models.RoomBlock, models.RoomType.name)
            .join(
                models.RoomType,
                models.RoomBlock.room_type_id == models.RoomType.id,
            )
            .where(models.RoomType.hotel_id == hotel_id)
            .order_by(models.RoomBlock.from_date, models.RoomBlock.id)
        )
    ).all()
    return [_block_dict(block, name) for block, name in rows]


@router.post("/hotels/{hotel_id}/room_blocks", status_code=HTTP_201_CREATED)
async def create_room_block(
    hotel_id: int,
    block_data: schemas.RoomBlockCreate,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    hotel = await db.get(models.Hotel, hotel_id)
    if hotel is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Hotel not found"
        )
    await _require_hotel_link(db, current_admin.id, hotel_id)

    room_type = await db.get(models.RoomType, block_data.room_type_id)
    if room_type is None or room_type.hotel_id != hotel_id:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND,
            detail="Room type not found in this hotel",
        )

    if block_data.from_date >= block_data.to_date:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail="from_date must be before to_date",
        )
    if block_data.from_date < date_type.today():
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail="from_date must be today or later",
        )

    overlap = await db.scalar(
        select(models.RoomBlock).where(
            models.RoomBlock.room_type_id == room_type.id,
            models.RoomBlock.from_date < block_data.to_date,
            models.RoomBlock.to_date > block_data.from_date,
        )
    )
    if overlap is not None:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="This room type is already blocked for these dates",
        )

    booked = await db.scalar(
        select(func.count())
        .select_from(models.Roomrent)
        .where(
            models.Roomrent.room_type_id == room_type.id,
            models.Roomrent.status.in_(ACTIVE_STATUSES),
            models.Roomrent.from_date < block_data.to_date,
            models.Roomrent.to_date > block_data.from_date,
        )
    )
    if booked:
        raise HTTPException(
            status_code=HTTP_409_CONFLICT,
            detail="These dates already have active bookings",
        )

    block = models.RoomBlock(
        room_type_id=room_type.id,
        from_date=block_data.from_date,
        to_date=block_data.to_date,
        reason=block_data.reason,
        created_by_admin_id=current_admin.id,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return _block_dict(block, room_type.name)


@router.delete("/room_blocks/{block_id}")
async def delete_room_block(
    block_id: int,
    current_admin: models.Admin = Depends(oauth2.get_current_admin),
    db: AsyncSession = Depends(database.get_db),
):
    block = await db.get(models.RoomBlock, block_id)
    if block is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Room block not found"
        )
    room_type = await db.get(models.RoomType, block.room_type_id)
    if room_type is None:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Room type not found"
        )
    await _require_hotel_link(db, current_admin.id, room_type.hotel_id)

    await db.delete(block)
    await db.commit()
    return {"status": "success"}