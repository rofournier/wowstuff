from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from ...services.wowhead_bis_store import WowheadBisStore
from ..schemas import BuildIndexEntry, BuildPayload


router = APIRouter(prefix="/api/v1", tags=["builds"])

store = WowheadBisStore()


@router.get("/builds", response_model=List[BuildIndexEntry])
def list_builds(
    class_slug: Optional[str] = Query(default=None),
    spec_slug: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
) -> List[Dict[str, Any]]:
    builds = store.list_builds()
    filtered: List[Dict[str, Any]] = []
    for b in builds:
        if spec_slug and b.get("spec_slug") != spec_slug:
            continue
        if role and b.get("role") != role:
            continue
        # Filter by class_slug by mapping from class_spec_role prefix.
        if class_slug:
            # class_spec_role looks like: "death_knight_blood_tank"
            # class_slug is like: "death-knight"
            norm_class = class_slug.replace("-", "_").lower()
            if not str(b.get("class_spec_role", "")).startswith(norm_class + "_") and str(b.get("class_spec_role", "") ) != norm_class:
                continue
        filtered.append(b)
    return filtered


@router.get("/builds/{class_spec_role}", response_model=BuildPayload)
def get_build(class_spec_role: str) -> Dict[str, Any]:
    try:
        return store.get_build_payload(class_spec_role)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown build: {class_spec_role}")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Build dataset missing for: {class_spec_role}")


@router.get("/builds/{class_spec_role}/variants")
def list_variants(class_spec_role: str) -> Dict[str, Any]:
    payload = get_build(class_spec_role)
    variants = payload.get("bis_gear", {}).get("variants", [])
    out = [{"index": i, "variant_name": v.get("variant_name")} for i, v in enumerate(variants)]
    return {"variants": out}


@router.get("/builds/{class_spec_role}/variants/{variant_index}/slots")
def list_slots(class_spec_role: str, variant_index: int) -> Dict[str, Any]:
    payload = get_build(class_spec_role)
    variants = payload.get("bis_gear", {}).get("variants", [])
    if variant_index < 0 or variant_index >= len(variants):
        raise HTTPException(status_code=404, detail="variant_index out of range")

    items_by_slot = variants[variant_index].get("items_by_slot", {}) or {}
    return {"slots": sorted(list(items_by_slot.keys()))}


@router.get("/builds/{class_spec_role}/variants/{variant_index}/slots/{slot_name}")
def get_slot_items(class_spec_role: str, variant_index: int, slot_name: str) -> Dict[str, Any]:
    payload = get_build(class_spec_role)
    variants = payload.get("bis_gear", {}).get("variants", [])
    if variant_index < 0 or variant_index >= len(variants):
        raise HTTPException(status_code=404, detail="variant_index out of range")

    items_by_slot = variants[variant_index].get("items_by_slot", {}) or {}
    if slot_name not in items_by_slot:
        raise HTTPException(status_code=404, detail=f"Unknown slot: {slot_name}")
    return {"slot_name": slot_name, "items": items_by_slot[slot_name]}


@router.get("/builds/{class_spec_role}/variants/{variant_index}/items/{item_id}")
def get_item_occurrences(class_spec_role: str, variant_index: int, item_id: int) -> Dict[str, Any]:
    payload = get_build(class_spec_role)
    variants = payload.get("bis_gear", {}).get("variants", [])
    if variant_index < 0 or variant_index >= len(variants):
        raise HTTPException(status_code=404, detail="variant_index out of range")

    items_by_slot = variants[variant_index].get("items_by_slot", {}) or {}
    occurrences: List[Dict[str, Any]] = []
    for slot, items in items_by_slot.items():
        for it in items:
            if it.get("item_id") == item_id:
                occurrences.append({"slot_name": slot, "item": it})

    return {"item_id": item_id, "occurrences": occurrences}

