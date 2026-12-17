"""Room type наполнение

Revision ID: 8eb9f8a10e44
Revises: 32ba6be89107
Create Date: 2026-12-16 22:04:22.354149

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8eb9f8a10e44'
down_revision: Union[str, Sequence[str], None] = '32ba6be89107'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "INSERT INTO category (name) VALUES ('Стандарт'), ('Люкс'), ('Премиум')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "DELETE FROM category WHERE name IN ('Стандарт', 'Люкс', 'Премиум')"
    )
