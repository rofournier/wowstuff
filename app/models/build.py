from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .bis_variant import BisVariant
    from .role import Role
    from .spec import Spec


class Build(Base):
    __tablename__ = "builds"
    __table_args__ = (UniqueConstraint("spec_id", "role_id", name="uq_builds_spec_role"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spec_id: Mapped[int] = mapped_column(ForeignKey("specs.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), index=True)
    guide_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    bis_gear_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    retrieved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    guide_metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    spec: Mapped["Spec"] = relationship("Spec", back_populates="builds")
    role: Mapped["Role"] = relationship("Role", back_populates="builds")
    bis_variants: Mapped[List["BisVariant"]] = relationship(
        "BisVariant",
        back_populates="build",
        cascade="all, delete-orphan",
        order_by="BisVariant.sort_order",
    )
