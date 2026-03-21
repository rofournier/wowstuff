from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...repositories.bis import BisRepository, class_spec_role_legacy
from ..schemas import (
    BuildIndexEntry,
    BuildPayload,
    RoleIndexEntry,
    VariantSummary,
)

router = APIRouter(prefix="/api/v1", tags=["builds"])


def _repo(db: Session = Depends(get_db)) -> BisRepository:
    return BisRepository(db)


@router.get("/builds", response_model=List[BuildIndexEntry])
def list_builds(repo: BisRepository = Depends(_repo)) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for wc, spec, role, b in repo.list_all_index_rows():
        rows.append(
            {
                "class_slug": wc.slug,
                "spec_slug": spec.slug,
                "spec_label": spec.label,
                "role": role.slug,
                "class_spec_role": class_spec_role_legacy(wc, spec, role),
                "guide_url": b.guide_url,
                "bis_gear_url": b.bis_gear_url,
            }
        )
    return rows


@router.get("/builds/{class_slug}", response_model=List[BuildIndexEntry])
def list_builds_for_class(class_slug: str, repo: BisRepository = Depends(_repo)) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for spec, role, b in repo.list_by_class(class_slug):
        wc = spec.wow_class
        rows.append(
            {
                "class_slug": wc.slug,
                "spec_slug": spec.slug,
                "spec_label": spec.label,
                "role": role.slug,
                "class_spec_role": class_spec_role_legacy(wc, spec, role),
                "guide_url": b.guide_url,
                "bis_gear_url": b.bis_gear_url,
            }
        )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Unknown class: {class_slug}")
    return rows


@router.get("/builds/{class_slug}/{spec_slug}", response_model=List[RoleIndexEntry])
def list_roles_for_spec(
    class_slug: str, spec_slug: str, repo: BisRepository = Depends(_repo)
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for role, b in repo.list_roles_for_spec(class_slug, spec_slug):
        spec = b.spec
        wc = spec.wow_class
        retrieved = b.retrieved_at.isoformat() if b.retrieved_at else None
        out.append(
            {
                "role": role.slug,
                "class_spec_role": class_spec_role_legacy(wc, spec, role),
                "guide_url": b.guide_url,
                "bis_gear_url": b.bis_gear_url,
                "retrieved_at": retrieved,
            }
        )
    if not out:
        raise HTTPException(status_code=404, detail=f"Unknown class/spec: {class_slug}/{spec_slug}")
    return out


@router.get("/builds/{class_slug}/{spec_slug}/{role_slug}", response_model=BuildPayload)
def get_build(
    class_slug: str,
    spec_slug: str,
    role_slug: str,
    repo: BisRepository = Depends(_repo),
) -> Dict[str, Any]:
    b = repo.get_build_by_slugs(class_slug, spec_slug, role_slug)
    if b is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown build: {class_slug}/{spec_slug}/{role_slug}",
        )
    return repo.build_payload(b)


@router.get("/builds/{class_slug}/{spec_slug}/{role_slug}/variants")
def list_variants(
    class_slug: str,
    spec_slug: str,
    role_slug: str,
    repo: BisRepository = Depends(_repo),
) -> Dict[str, Any]:
    b = repo.get_build_by_slugs(class_slug, spec_slug, role_slug)
    if b is None:
        raise HTTPException(status_code=404, detail="Build not found")
    variants = sorted(b.bis_variants, key=lambda x: x.sort_order)
    return {
        "variants": [
            VariantSummary(id=v.id, sort_order=v.sort_order, variant_name=v.variant_name).model_dump()
            for v in variants
        ]
    }


@router.get("/builds/{class_slug}/{spec_slug}/{role_slug}/variants/{variant_id}/slots")
def list_slots(
    class_slug: str,
    spec_slug: str,
    role_slug: str,
    variant_id: int,
    repo: BisRepository = Depends(_repo),
) -> Dict[str, Any]:
    b = repo.get_build_by_slugs(class_slug, spec_slug, role_slug)
    if b is None:
        raise HTTPException(status_code=404, detail="Build not found")
    v = repo.get_variant(b, variant_id)
    if v is None:
        raise HTTPException(status_code=404, detail="variant_id not found")
    slots = {bi.slot_name for bi in v.bis_items}
    return {"slots": sorted(slots)}


@router.get("/builds/{class_slug}/{spec_slug}/{role_slug}/variants/{variant_id}/slots/{slot_name}")
def get_slot_items(
    class_slug: str,
    spec_slug: str,
    role_slug: str,
    variant_id: int,
    slot_name: str,
    repo: BisRepository = Depends(_repo),
) -> Dict[str, Any]:
    b = repo.get_build_by_slugs(class_slug, spec_slug, role_slug)
    if b is None:
        raise HTTPException(status_code=404, detail="Build not found")
    v = repo.get_variant(b, variant_id)
    if v is None:
        raise HTTPException(status_code=404, detail="variant_id not found")
    items = [bi for bi in v.bis_items if bi.slot_name == slot_name]
    if not items:
        raise HTTPException(status_code=404, detail=f"Unknown slot: {slot_name}")
    return {
        "slot_name": slot_name,
        "items": [
            {
                "item_name": it.item_name,
                "source": it.source,
                "item_url": it.item_url,
                "item_id": it.item_id,
                "item_image_url": it.item_image_url,
            }
            for it in items
        ],
    }


@router.get("/builds/{class_slug}/{spec_slug}/{role_slug}/variants/{variant_id}/items/{item_id}")
def get_item_occurrences(
    class_slug: str,
    spec_slug: str,
    role_slug: str,
    variant_id: int,
    item_id: int,
    repo: BisRepository = Depends(_repo),
) -> Dict[str, Any]:
    b = repo.get_build_by_slugs(class_slug, spec_slug, role_slug)
    if b is None:
        raise HTTPException(status_code=404, detail="Build not found")
    v = repo.get_variant(b, variant_id)
    if v is None:
        raise HTTPException(status_code=404, detail="variant_id not found")
    occurrences: List[Dict[str, Any]] = []
    for bi in v.bis_items:
        if bi.item_id == item_id:
            occurrences.append(
                {
                    "slot_name": bi.slot_name,
                    "item": {
                        "item_name": bi.item_name,
                        "source": bi.source,
                        "item_url": bi.item_url,
                        "item_id": bi.item_id,
                        "item_image_url": bi.item_image_url,
                    },
                }
            )
    return {"item_id": item_id, "occurrences": occurrences}
