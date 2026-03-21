from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BisItem(BaseModel):
    item_name: str
    source: Optional[str] = None
    item_url: Optional[str] = None
    item_id: Optional[int] = None
    item_image_url: Optional[str] = None
    item_level: Optional[int] = None
    bind_text: Optional[str] = None
    inventory_slot: Optional[str] = None
    armor_type: Optional[str] = None
    armor: Optional[int] = None
    durability_text: Optional[str] = None
    required_classes: Optional[str] = None
    required_level: Optional[int] = None
    sell_price: Optional[str] = None
    stats_text: Optional[str] = None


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


class BuildSummary(BaseModel):
    """Entry for global / class listings."""

    class_slug: str
    spec_slug: str
    spec_label: Optional[str] = None
    role: str
    class_spec_role: str
    guide_url: Optional[str] = None
    bis_gear_url: Optional[str] = None
    retrieved_at: Optional[str] = None


class SpecRoleOption(BaseModel):
    """When multiple builds exist for the same class+spec (different roles)."""

    role: str
    class_spec_role: str
    guide_url: Optional[str] = None
    bis_gear_url: Optional[str] = None
    title: Optional[str] = None


class SpecDisambiguation(BaseModel):
    """GET /builds/{class}/{spec} when more than one role."""

    class_slug: str
    spec_slug: str
    spec_label: Optional[str] = None
    roles: List[SpecRoleOption]
    detail: str = Field(
        default="Use GET /api/v1/builds/{class}/{spec}/{role} for full variants and items.",
    )


