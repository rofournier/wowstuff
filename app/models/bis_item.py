from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .bis_variant import BisVariant


class BisItem(Base):
    __tablename__ = "bis_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("bis_variants.id", ondelete="CASCADE"), index=True)
    slot_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    item_name: Mapped[str] = mapped_column(String(512), nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    item_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    item_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    item_image_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    bis_variant: Mapped["BisVariant"] = relationship("BisVariant", back_populates="bis_items")
