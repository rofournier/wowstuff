"""initial bis schema

Revision ID: 20260321_0001
Revises:
Create Date: 2026-03-21

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260321_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "wow_class",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(op.f("ix_wow_class_slug"), "wow_class", ["slug"], unique=False)

    op.create_table(
        "role",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(op.f("ix_role_code"), "role", ["code"], unique=False)

    op.create_table(
        "spec",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("label", sa.String(length=256), nullable=True),
        sa.ForeignKeyConstraint(["class_id"], ["wow_class.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("class_id", "slug", name="uq_spec_class_slug"),
    )
    op.create_index(op.f("ix_spec_class_id"), "spec", ["class_id"], unique=False)
    op.create_index(op.f("ix_spec_slug"), "spec", ["slug"], unique=False)

    op.create_table(
        "spec_role",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("spec_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["role.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["spec_id"], ["spec.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("spec_id", "role_id", name="uq_spec_role"),
    )
    op.create_index(op.f("ix_spec_role_role_id"), "spec_role", ["role_id"], unique=False)
    op.create_index(op.f("ix_spec_role_spec_id"), "spec_role", ["spec_id"], unique=False)

    op.create_table(
        "build",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("spec_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("class_spec_role", sa.String(length=256), nullable=False),
        sa.Column("guide_url", sa.Text(), nullable=True),
        sa.Column("bis_gear_url", sa.Text(), nullable=True),
        sa.Column("retrieved_at", sa.String(length=64), nullable=True),
        sa.Column("guide_metadata_json", sa.Text(), nullable=True),
        sa.Column("build_block_json", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["role_id"], ["role.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["spec_id"], ["spec.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("class_spec_role", name="uq_build_class_spec_role"),
        sa.UniqueConstraint("spec_id", "role_id", name="uq_build_spec_role"),
    )
    op.create_index(op.f("ix_build_class_spec_role"), "build", ["class_spec_role"], unique=False)
    op.create_index(op.f("ix_build_role_id"), "build", ["role_id"], unique=False)
    op.create_index(op.f("ix_build_spec_id"), "build", ["spec_id"], unique=False)

    op.create_table(
        "bis_variant",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("build_id", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=512), nullable=False),
        sa.ForeignKeyConstraint(["build_id"], ["build.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bis_variant_build_id"), "bis_variant", ["build_id"], unique=False)

    op.create_table(
        "bis_item",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("slot_name", sa.String(length=128), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(length=512), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=True),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("item_url", sa.Text(), nullable=True),
        sa.Column("item_image_url", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["variant_id"], ["bis_variant.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bis_item_variant_id"), "bis_item", ["variant_id"], unique=False)

    role_table = sa.table(
        "role",
        sa.column("code", sa.String(length=32)),
    )
    op.bulk_insert(
        role_table,
        [
            {"code": "dps"},
            {"code": "tank"},
            {"code": "heal"},
        ],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_bis_item_variant_id"), table_name="bis_item")
    op.drop_table("bis_item")
    op.drop_index(op.f("ix_bis_variant_build_id"), table_name="bis_variant")
    op.drop_table("bis_variant")
    op.drop_index(op.f("ix_build_spec_id"), table_name="build")
    op.drop_index(op.f("ix_build_role_id"), table_name="build")
    op.drop_index(op.f("ix_build_class_spec_role"), table_name="build")
    op.drop_table("build")
    op.drop_index(op.f("ix_spec_role_spec_id"), table_name="spec_role")
    op.drop_index(op.f("ix_spec_role_role_id"), table_name="spec_role")
    op.drop_table("spec_role")
    op.drop_index(op.f("ix_spec_slug"), table_name="spec")
    op.drop_index(op.f("ix_spec_class_id"), table_name="spec")
    op.drop_table("spec")
    op.drop_index(op.f("ix_role_code"), table_name="role")
    op.drop_table("role")
    op.drop_index(op.f("ix_wow_class_slug"), table_name="wow_class")
    op.drop_table("wow_class")
