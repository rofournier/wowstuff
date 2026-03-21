from __future__ import annotations

from typing import TYPE_CHECKING, List

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .build import Build
    from .wow_class import WowClass


class Spec(Base):
    __tablename__ = "specs"
    __table_args__ = (UniqueConstraint("class_id", "slug", name="uq_specs_class_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("wow_classes.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str | None] = mapped_column(String(128), nullable=True)

    wow_class: Mapped["WowClass"] = relationship("WowClass", back_populates="specs")
    builds: Mapped[List["Build"]] = relationship("Build", back_populates="spec", cascade="all, delete-orphan")
