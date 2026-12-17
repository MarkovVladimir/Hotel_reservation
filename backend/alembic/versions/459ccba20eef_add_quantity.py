"""Add quantity

Revision ID: 459ccba20eef
Revises: 8eb9f8a10e44
Create Date: 2026-12-16 22:47:29.078713

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '459ccba20eef'
down_revision: Union[str, Sequence[str], None] = '8eb9f8a10e44'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "room_type",
        sa.Column("quantity", sa.BigInteger(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("room_type", "quantity")
