from __future__ import annotations

from typing import TYPE_CHECKING, List

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .bis_item import BisItem
    from .build import Build


class BisVariant(Base):
    __tablename__ = "bis_variants"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    build_id: Mapped[int] = mapped_column(ForeignKey("builds.id", ondelete="CASCADE"), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    variant_name: Mapped[str] = mapped_column(String(512), nullable=False)

    build: Mapped["Build"] = relationship("Build", back_populates="bis_variants")
    bis_items: Mapped[List["BisItem"]] = relationship(
        "BisItem",
        back_populates="bis_variant",
        cascade="all, delete-orphan",
    )
