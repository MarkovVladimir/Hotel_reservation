from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import database, models

router = APIRouter(tags=["Category"])


@router.get("/categories")
async def get_categories(
    db: AsyncSession = Depends(database.get_db),
):
    categories = (
        await db.scalars(select(models.Category).order_by(models.Category.id))
    ).all()

    return [{"id": category.id, "name": category.name} for category in categories]