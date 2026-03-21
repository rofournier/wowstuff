"""add healer role (dataset uses healer not heal)

Revision ID: 20260321_0002
Revises: 20260321_0001
Create Date: 2026-03-21

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260321_0002"
down_revision: Union[str, None] = "20260321_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    r = conn.execute(sa.text("SELECT 1 FROM role WHERE code = 'healer'")).fetchone()
    if not r:
        conn.execute(sa.text("INSERT INTO role (code) VALUES ('healer')"))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM role WHERE code = 'healer'"))
