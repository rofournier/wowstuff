from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..models import BisItem, BisVariant, Build, Role, Spec, WowClass


def normalize_slug(value: str) -> str:
    return value.strip().lower().replace("_", "-")


def class_spec_role_legacy(wc: WowClass, spec: Spec, role: Role) -> str:
    """Matches former JSON key e.g. death_knight_frost_dps."""
    c = wc.slug.replace("-", "_")
    return f"{c}_{spec.slug}_{role.slug}"


class BisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _base_build_query(self):
        return (
            select(Build)
            .join(Spec, Build.spec_id == Spec.id)
            .join(WowClass, Spec.class_id == WowClass.id)
            .join(Role, Build.role_id == Role.id)
        )

    def get_build_by_slugs(
        self, class_slug: str, spec_slug: str, role_slug: str
    ) -> Optional[Build]:
        cs, ss, rs = normalize_slug(class_slug), normalize_slug(spec_slug), normalize_slug(role_slug)
        stmt = (
            self._base_build_query()
            .where(WowClass.slug == cs, Spec.slug == ss, Role.slug == rs)
            .options(
                joinedload(Build.spec).joinedload(Spec.wow_class),
                joinedload(Build.role),
                joinedload(Build.bis_variants).joinedload(BisVariant.bis_items),
            )
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def list_all_index_rows(self) -> List[Tuple[WowClass, Spec, Role, Build]]:
        stmt = (
            self._base_build_query()
            .options(joinedload(Build.spec).joinedload(Spec.wow_class), joinedload(Build.role))
            .order_by(WowClass.slug, Spec.slug, Role.slug)
        )
        rows = self.db.execute(stmt).unique().scalars().all()
        out: List[Tuple[WowClass, Spec, Role, Build]] = []
        for b in rows:
            spec = b.spec
            wc = spec.wow_class
            role = b.role
            out.append((wc, spec, role, b))
        return out

    def list_by_class(self, class_slug: str) -> List[Tuple[Spec, Role, Build]]:
        cs = normalize_slug(class_slug)
        stmt = (
            self._base_build_query()
            .where(WowClass.slug == cs)
            .options(joinedload(Build.spec).joinedload(Spec.wow_class), joinedload(Build.role))
            .order_by(Spec.slug, Role.slug)
        )
        builds = self.db.execute(stmt).unique().scalars().all()
        return [(b.spec, b.role, b) for b in builds]

    def list_roles_for_spec(self, class_slug: str, spec_slug: str) -> List[Tuple[Role, Build]]:
        cs, ss = normalize_slug(class_slug), normalize_slug(spec_slug)
        stmt = (
            self._base_build_query()
            .where(WowClass.slug == cs, Spec.slug == ss)
            .options(joinedload(Build.spec).joinedload(Spec.wow_class), joinedload(Build.role))
            .order_by(Role.slug)
        )
        builds = self.db.execute(stmt).unique().scalars().all()
        return [(b.role, b) for b in builds]

    def get_variant(self, build: Build, variant_id: int) -> Optional[BisVariant]:
        stmt = (
            select(BisVariant)
            .where(BisVariant.build_id == build.id, BisVariant.id == variant_id)
            .options(joinedload(BisVariant.bis_items))
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def build_payload(self, build: Build) -> Dict[str, Any]:
        """Full JSON-shaped payload (legacy shape)."""
        spec = build.spec
        wc = spec.wow_class
        role = build.role
        meta: Dict[str, Any] = {}
        if build.guide_metadata_json:
            try:
                meta = json.loads(build.guide_metadata_json)
            except json.JSONDecodeError:
                meta = {}

        retrieved: Optional[str] = None
        if build.retrieved_at:
            if isinstance(build.retrieved_at, datetime):
                retrieved = build.retrieved_at.isoformat()

        variants_out: List[Dict[str, Any]] = []
        for v in sorted(build.bis_variants, key=lambda x: x.sort_order):
            items_by_slot: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
            for bi in v.bis_items:
                slot = bi.slot_name
                items_by_slot[slot].append(
                    {
                        "item_name": bi.item_name,
                        "source": bi.source,
                        "item_url": bi.item_url,
                        "item_id": bi.item_id,
                        "item_image_url": bi.item_image_url,
                    }
                )
            variants_out.append(
                {
                    "variant_name": v.variant_name,
                    "items_by_slot": {k: items_by_slot[k] for k in sorted(items_by_slot.keys())},
                }
            )

        return {
            "build": {
                "class_slug": wc.slug,
                "class_anchor": wc.slug,
                "spec_slug": spec.slug,
                "spec_label": spec.label,
                "role": role.slug,
                "class_spec_role": class_spec_role_legacy(wc, spec, role),
                "guide_url": build.guide_url,
                "bis_gear_url": build.bis_gear_url,
            },
            "guide_metadata": meta,
            "bis_gear": {"variants": variants_out},
            "retrieved_at": retrieved,
        }
