"""Create a comma

Revision ID: 9ae25c11dd83
Revises: 459ccba20eef
Create Date: 2026-12-17 15:18:39.780304

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '9ae25c11dd83'
down_revision: Union[str, Sequence[str], None] = '459ccba20eef'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
