"""rename role table to wow_role (SQL keyword conflict)

Revision ID: 20260321_0003
Revises: 20260321_0002
Create Date: 2026-03-21

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "20260321_0003"
down_revision: Union[str, None] = "20260321_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("role", "wow_role")


def downgrade() -> None:
    op.rename_table("wow_role", "role")
