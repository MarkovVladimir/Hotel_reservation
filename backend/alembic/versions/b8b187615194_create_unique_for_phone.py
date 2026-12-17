"""Create unique for phone

Revision ID: b8b187615194
Revises: 0f3acc298e10
Create Date: 2026-12-16 19:42:13.782248

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8b187615194'
down_revision: Union[str, Sequence[str], None] = '0f3acc298e10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("user", "phone", existing_type=sa.String())
    op.create_unique_constraint("uq_user_phone", "user", ["phone"])


def downgrade() -> None:
    op.alter_column("user", "phone", existing_type=sa.String(), nullable=True)
    op.drop_constraint("uq_user_phone", "user", type_="unique")
