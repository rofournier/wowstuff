from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BisItem(BaseModel):
    item_name: str
    source: Optional[str] = None
    item_url: Optional[str] = None
    item_id: Optional[int] = None
    item_image_url: Optional[str] = None


class BisVariant(BaseModel):
    variant_name: str
    items_by_slot: Dict[str, List[BisItem]] = Field(default_factory=dict)


class GuideMetadata(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    author: Optional[str] = None
    rating: Optional[str] = None
    comments: Optional[str] = None
    expansion: Optional[str] = None
    guide_url: Optional[str] = None


class BuildPayload(BaseModel):
    build: Dict[str, Any]
    guide_metadata: GuideMetadata
    bis_gear: Dict[str, Any]
    retrieved_at: Optional[str] = None


class BuildIndexEntry(BaseModel):
    """Compact row for global or per-class listings."""

    class_slug: str
    spec_slug: str
    spec_label: Optional[str] = None
    role: Optional[str] = None
    class_spec_role: str
    guide_url: Optional[str] = None
    bis_gear_url: Optional[str] = None


class RoleIndexEntry(BaseModel):
    """Per-role summary under GET /builds/{class}/{spec}."""

    role: str
    class_spec_role: str
    guide_url: Optional[str] = None
    bis_gear_url: Optional[str] = None
    retrieved_at: Optional[str] = None


class VariantSummary(BaseModel):
    id: int
    sort_order: int
    variant_name: str
