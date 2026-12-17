"""Creae admin person

Revision ID: 32ba6be89107
Revises: b8b187615194
Create Date: 2026-12-16 20:23:03.783133

"""
from typing import Sequence, Union
from dotenv import load_dotenv
from os import getenv
from alembic import op
import sqlalchemy as sa

from app.utils import encode

load_dotenv()

# revision identifiers, used by Alembic.
revision: str = '32ba6be89107'
down_revision: Union[str, Sequence[str], None] = 'b8b187615194'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(f"INSERT INTO admin (email, password_hash) VALUES ('{getenv('admin_email')}', '{encode(getenv('admin_password'))}')")


def downgrade() -> None:
    op.execute(f"DELETE FROM admin AS a WHERE a.email = '{getenv('admin_email')}'")
