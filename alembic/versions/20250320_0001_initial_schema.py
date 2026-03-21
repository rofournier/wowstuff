"""initial schema

Revision ID: 0001
Revises:
Create Date: 2025-03-20

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "wow_classes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(op.f("ix_wow_classes_slug"), "wow_classes", ["slug"], unique=False)

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(op.f("ix_roles_slug"), "roles", ["slug"], unique=False)

    op.create_table(
        "specs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=True),
        sa.ForeignKeyConstraint(["class_id"], ["wow_classes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("class_id", "slug", name="uq_specs_class_slug"),
    )
    op.create_index(op.f("ix_specs_class_id"), "specs", ["class_id"], unique=False)

    op.create_table(
        "builds",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("spec_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("guide_url", sa.String(length=1024), nullable=True),
        sa.Column("bis_gear_url", sa.String(length=1024), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("guide_metadata_json", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["spec_id"], ["specs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("spec_id", "role_id", name="uq_builds_spec_role"),
    )
    op.create_index(op.f("ix_builds_spec_id"), "builds", ["spec_id"], unique=False)
    op.create_index(op.f("ix_builds_role_id"), "builds", ["role_id"], unique=False)

    op.create_table(
        "bis_variants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("build_id", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("variant_name", sa.String(length=512), nullable=False),
        sa.ForeignKeyConstraint(["build_id"], ["builds.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bis_variants_build_id"), "bis_variants", ["build_id"], unique=False)

    op.create_table(
        "bis_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("slot_name", sa.String(length=64), nullable=False),
        sa.Column("item_name", sa.String(length=512), nullable=False),
        sa.Column("source", sa.String(length=512), nullable=True),
        sa.Column("item_url", sa.String(length=1024), nullable=True),
        sa.Column("item_id", sa.Integer(), nullable=True),
        sa.Column("item_image_url", sa.String(length=1024), nullable=True),
        sa.ForeignKeyConstraint(["variant_id"], ["bis_variants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bis_items_variant_id"), "bis_items", ["variant_id"], unique=False)
    op.create_index(op.f("ix_bis_items_slot_name"), "bis_items", ["slot_name"], unique=False)
    op.create_index(op.f("ix_bis_items_item_id"), "bis_items", ["item_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_bis_items_item_id"), table_name="bis_items")
    op.drop_index(op.f("ix_bis_items_slot_name"), table_name="bis_items")
    op.drop_index(op.f("ix_bis_items_variant_id"), table_name="bis_items")
    op.drop_table("bis_items")
    op.drop_index(op.f("ix_bis_variants_build_id"), table_name="bis_variants")
    op.drop_table("bis_variants")
    op.drop_index(op.f("ix_builds_role_id"), table_name="builds")
    op.drop_index(op.f("ix_builds_spec_id"), table_name="builds")
    op.drop_table("builds")
    op.drop_index(op.f("ix_specs_class_id"), table_name="specs")
    op.drop_table("specs")
    op.drop_index(op.f("ix_roles_slug"), table_name="roles")
    op.drop_table("roles")
    op.drop_index(op.f("ix_wow_classes_slug"), table_name="wow_classes")
    op.drop_table("wow_classes")
