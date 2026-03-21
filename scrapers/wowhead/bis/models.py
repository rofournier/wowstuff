from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class GuideMetadata:
    title: Optional[str] = None
    category: Optional[str] = None
    author: Optional[str] = None
    rating: Optional[str] = None
    comments: Optional[str] = None
    expansion: Optional[str] = None
    guide_url: Optional[str] = None


@dataclass(frozen=True)
class BisItem:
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
    stats_text: Optional[str] = None
    durability_text: Optional[str] = None
    required_classes: Optional[str] = None
    required_level: Optional[int] = None
    sell_price: Optional[str] = None


def bis_item_to_json_dict(item: BisItem) -> Dict[str, Any]:
    """Serialize for JSON output; omit keys with value None."""
    return {k: v for k, v in asdict(item).items() if v is not None}


@dataclass(frozen=True)
class BisVariant:
    variant_name: str = "default"
    items_by_slot: Dict[str, List[BisItem]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.items_by_slot is None:
            object.__setattr__(self, "items_by_slot", {})


@dataclass(frozen=True)
class BisGearBuild:
    build: Dict[str, Any]
    guide_metadata: GuideMetadata
    bis_gear: Dict[str, Any]
    retrieved_at: str

    def to_json_dict(self) -> Dict[str, Any]:
        return {
            "build": self.build,
            "guide_metadata": asdict(self.guide_metadata),
            "bis_gear": self.bis_gear,
            "retrieved_at": self.retrieved_at,
        }


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

