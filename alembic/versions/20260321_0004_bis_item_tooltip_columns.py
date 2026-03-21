"""bis_item tooltip / quick facts columns

Revision ID: 20260321_0004
Revises: 20260321_0003
Create Date: 2026-03-21

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260321_0004"
down_revision: Union[str, None] = "20260321_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("bis_item", sa.Column("item_level", sa.Integer(), nullable=True))
    op.add_column("bis_item", sa.Column("bind_text", sa.String(length=256), nullable=True))
    op.add_column("bis_item", sa.Column("inventory_slot", sa.String(length=64), nullable=True))
    op.add_column("bis_item", sa.Column("armor_type", sa.String(length=32), nullable=True))
    op.add_column("bis_item", sa.Column("armor", sa.Integer(), nullable=True))
    op.add_column("bis_item", sa.Column("durability_text", sa.String(length=128), nullable=True))
    op.add_column("bis_item", sa.Column("required_classes", sa.String(length=256), nullable=True))
    op.add_column("bis_item", sa.Column("required_level", sa.Integer(), nullable=True))
    op.add_column("bis_item", sa.Column("sell_price", sa.String(length=64), nullable=True))
    op.add_column("bis_item", sa.Column("stats_text", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("bis_item", "stats_text")
    op.drop_column("bis_item", "sell_price")
    op.drop_column("bis_item", "required_level")
    op.drop_column("bis_item", "required_classes")
    op.drop_column("bis_item", "durability_text")
    op.drop_column("bis_item", "armor")
    op.drop_column("bis_item", "armor_type")
    op.drop_column("bis_item", "inventory_slot")
    op.drop_column("bis_item", "bind_text")
    op.drop_column("bis_item", "item_level")
