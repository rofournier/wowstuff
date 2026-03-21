from __future__ import annotations

from typing import List, Optional

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class WowClass(Base):
    __tablename__ = "wow_class"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)

    specs: Mapped[List["Spec"]] = relationship(back_populates="wow_class", cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "wow_role"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)

    spec_roles: Mapped[List["SpecRole"]] = relationship(back_populates="role")
    builds: Mapped[List["Build"]] = relationship(back_populates="role")


class Spec(Base):
    __tablename__ = "spec"
    __table_args__ = (UniqueConstraint("class_id", "slug", name="uq_spec_class_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("wow_class.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(128), index=True)
    label: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)

    wow_class: Mapped["WowClass"] = relationship(back_populates="specs")
    spec_roles: Mapped[List["SpecRole"]] = relationship(back_populates="spec", cascade="all, delete-orphan")
    builds: Mapped[List["Build"]] = relationship(back_populates="spec")


class SpecRole(Base):
    """Which roles a spec can have (populated from imported builds)."""

    __tablename__ = "spec_role"
    __table_args__ = (UniqueConstraint("spec_id", "role_id", name="uq_spec_role"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spec_id: Mapped[int] = mapped_column(ForeignKey("spec.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("wow_role.id", ondelete="CASCADE"), index=True)

    spec: Mapped["Spec"] = relationship(back_populates="spec_roles")
    role: Mapped["Role"] = relationship(back_populates="spec_roles")


class Build(Base):
    __tablename__ = "build"
    __table_args__ = (
        UniqueConstraint("spec_id", "role_id", name="uq_build_spec_role"),
        UniqueConstraint("class_spec_role", name="uq_build_class_spec_role"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spec_id: Mapped[int] = mapped_column(ForeignKey("spec.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("wow_role.id", ondelete="RESTRICT"), index=True)
    class_spec_role: Mapped[str] = mapped_column(String(256), unique=True, index=True)
    guide_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bis_gear_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retrieved_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    guide_metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    build_block_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    spec: Mapped["Spec"] = relationship(back_populates="builds")
    role: Mapped["Role"] = relationship(back_populates="builds")
    variants: Mapped[List["BisVariant"]] = relationship(
        back_populates="build", cascade="all, delete-orphan", order_by="BisVariant.sort_order"
    )


class BisVariant(Base):
    __tablename__ = "bis_variant"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    build_id: Mapped[int] = mapped_column(ForeignKey("build.id", ondelete="CASCADE"), index=True)
    sort_order: Mapped[int] = mapped_column(default=0)
    name: Mapped[str] = mapped_column(String(512))

    build: Mapped["Build"] = relationship(back_populates="variants")
    items: Mapped[List["BisItem"]] = relationship(
        back_populates="variant", cascade="all, delete-orphan", order_by="BisItem.sort_order"
    )


class BisItem(Base):
    __tablename__ = "bis_item"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("bis_variant.id", ondelete="CASCADE"), index=True)
    slot_name: Mapped[str] = mapped_column(String(128))
    sort_order: Mapped[int] = mapped_column(default=0)
    item_name: Mapped[str] = mapped_column(String(512))
    item_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    item_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    item_image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    item_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bind_text: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    inventory_slot: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    armor_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    armor: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    durability_text: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    required_classes: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    required_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sell_price: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    stats_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    variant: Mapped["BisVariant"] = relationship(back_populates="items")
