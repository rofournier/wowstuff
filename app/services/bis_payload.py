from __future__ import annotations

import json
from typing import Any, Dict, List

from sqlalchemy.orm import selectinload

from ..api.schemas import BuildPayload, BuildSummary, GuideMetadata
from ..db.models import BisItem, BisVariant, Build, Role, Spec, WowClass


def bis_gear_dict_from_build(build: Build) -> Dict[str, Any]:
    variants_out: List[Dict[str, Any]] = []
    for v in sorted(build.variants, key=lambda x: x.sort_order):
        items_by_slot: Dict[str, List[Dict[str, Any]]] = {}
        for it in sorted(v.items, key=lambda x: (x.slot_name, x.sort_order)):
            d = {
                "item_name": it.item_name,
                "source": it.source,
                "item_url": it.item_url,
                "item_id": it.item_id,
                "item_image_url": it.item_image_url,
                "item_level": it.item_level,
                "bind_text": it.bind_text,
                "inventory_slot": it.inventory_slot,
                "armor_type": it.armor_type,
                "armor": it.armor,
                "durability_text": it.durability_text,
                "required_classes": it.required_classes,
                "required_level": it.required_level,
                "sell_price": it.sell_price,
                "stats_text": it.stats_text,
            }
            d = {k: v for k, v in d.items() if v is not None}
            items_by_slot.setdefault(it.slot_name, []).append(d)
        variants_out.append({"variant_name": v.name, "items_by_slot": items_by_slot})
    return {"variants": variants_out}


def build_payload_from_orm(build: Build) -> BuildPayload:
    guide_raw: Dict[str, Any] = {}
    if build.guide_metadata_json:
        guide_raw = json.loads(build.guide_metadata_json)
    build_raw: Dict[str, Any] = {}
    if build.build_block_json:
        build_raw = json.loads(build.build_block_json)

    return BuildPayload(
        build=build_raw,
        guide_metadata=GuideMetadata.model_validate(guide_raw),
        bis_gear=bis_gear_dict_from_build(build),
        retrieved_at=build.retrieved_at,
    )


def build_summary_from_orm(build: Build) -> BuildSummary:
    wc = build.spec.wow_class
    return BuildSummary(
        class_slug=wc.slug,
        spec_slug=build.spec.slug,
        spec_label=build.spec.label,
        role=build.role.code,
        class_spec_role=build.class_spec_role,
        guide_url=build.guide_url,
        bis_gear_url=build.bis_gear_url,
        retrieved_at=build.retrieved_at,
    )


def eager_build_options():
    return (
        selectinload(Build.spec).selectinload(Spec.wow_class),
        selectinload(Build.role),
        selectinload(Build.variants).selectinload(BisVariant.items),
    )


def normalize_slug(segment: str) -> str:
    return segment.strip().lower().replace("_", "-")


def normalize_role_param(role: str) -> str:
    r = role.strip().lower()
    if r == "heal":
        return "healer"
    return r
