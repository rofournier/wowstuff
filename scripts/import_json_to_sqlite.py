#!/usr/bin/env python3
"""
Import Wowhead BIS JSON dataset (index.json + per-build files) into SQLite.

Usage (from project root):
  DATABASE_URL=sqlite:///data/bis.sqlite3 BIS_DATA_ROOT=data/wowhead/bis \\
    python scripts/import_json_to_sqlite.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import bis_data_root
from app.db.models import BisItem, BisVariant, Build, Role, Spec, SpecRole, WowClass
from app.db.session import get_engine, session_scope


def _load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_or_create_class(session: Session, slug: str, name: Optional[str]) -> WowClass:
    q = select(WowClass).where(WowClass.slug == slug)
    wc = session.execute(q).scalar_one_or_none()
    if wc:
        if name and not wc.name:
            wc.name = name
        return wc
    wc = WowClass(slug=slug, name=name)
    session.add(wc)
    session.flush()
    return wc


def _get_or_create_spec(session: Session, class_id: int, slug: str, label: Optional[str]) -> Spec:
    q = select(Spec).where(Spec.class_id == class_id, Spec.slug == slug)
    sp = session.execute(q).scalar_one_or_none()
    if sp:
        if label and not sp.label:
            sp.label = label
        return sp
    sp = Spec(class_id=class_id, slug=slug, label=label)
    session.add(sp)
    session.flush()
    return sp


def _normalize_role_code(code: str) -> str:
    c = (code or "").strip().lower()
    if c == "heal":
        return "healer"
    return c


def _get_role(session: Session, code: str) -> Role:
    code = _normalize_role_code(code)
    q = select(Role).where(Role.code == code)
    r = session.execute(q).scalar_one_or_none()
    if not r:
        raise KeyError(f"Unknown role code in DB (run migrations): {code!r}")
    return r


def _ensure_spec_role(session: Session, spec_id: int, role_id: int) -> None:
    q = select(SpecRole).where(SpecRole.spec_id == spec_id, SpecRole.role_id == role_id)
    if session.execute(q).scalar_one_or_none():
        return
    session.add(SpecRole(spec_id=spec_id, role_id=role_id))


def _delete_build_if_exists(session: Session, class_spec_role: str) -> None:
    q = (
        select(Build)
        .where(Build.class_spec_role == class_spec_role)
        .options(selectinload(Build.variants).selectinload(BisVariant.items))
    )
    b = session.execute(q).scalar_one_or_none()
    if b:
        session.delete(b)
        session.flush()


def _import_build_payload(session: Session, payload: Dict[str, Any], class_spec_role: str) -> None:
    build_block = payload.get("build") or {}
    guide_meta = payload.get("guide_metadata") or {}
    bis_gear = payload.get("bis_gear") or {}
    retrieved_at = payload.get("retrieved_at")

    class_slug = (build_block.get("class_slug") or "").strip()
    spec_slug = (build_block.get("spec_slug") or "").strip()
    spec_label = build_block.get("spec_label")
    role_code = build_block.get("role") or ""

    if not class_slug or not spec_slug:
        raise ValueError(f"Missing class_slug/spec_slug for {class_spec_role}")

    wc = _get_or_create_class(session, class_slug, name=None)
    sp = _get_or_create_spec(session, wc.id, spec_slug, spec_label)
    role = _get_role(session, role_code)
    _ensure_spec_role(session, sp.id, role.id)

    _delete_build_if_exists(session, class_spec_role)

    guide_json = json.dumps(guide_meta, ensure_ascii=False)
    build_json = json.dumps(build_block, ensure_ascii=False)

    b = Build(
        spec_id=sp.id,
        role_id=role.id,
        class_spec_role=class_spec_role,
        guide_url=build_block.get("guide_url"),
        bis_gear_url=build_block.get("bis_gear_url"),
        retrieved_at=retrieved_at,
        guide_metadata_json=guide_json,
        build_block_json=build_json,
    )
    session.add(b)
    session.flush()

    variants: List[Dict[str, Any]] = bis_gear.get("variants") or []
    for vi, v in enumerate(variants):
        vname = v.get("variant_name") or f"variant_{vi}"
        bv = BisVariant(build_id=b.id, sort_order=vi, name=vname)
        session.add(bv)
        session.flush()
        items_by_slot: Dict[str, Any] = v.get("items_by_slot") or {}
        sort_counter = 0
        for slot_name, items in items_by_slot.items():
            if not isinstance(items, list):
                continue
            for it in items:
                if not isinstance(it, dict):
                    continue
                bi = BisItem(
                    variant_id=bv.id,
                    slot_name=slot_name,
                    sort_order=sort_counter,
                    item_name=it.get("item_name") or "",
                    item_id=it.get("item_id"),
                    source=it.get("source"),
                    item_url=it.get("item_url"),
                    item_image_url=it.get("item_image_url"),
                    item_level=it.get("item_level"),
                    bind_text=it.get("bind_text"),
                    inventory_slot=it.get("inventory_slot"),
                    armor_type=it.get("armor_type"),
                    armor=it.get("armor"),
                    durability_text=it.get("durability_text"),
                    required_classes=it.get("required_classes"),
                    required_level=it.get("required_level"),
                    sell_price=it.get("sell_price"),
                    stats_text=it.get("stats_text"),
                )
                session.add(bi)
                sort_counter += 1


def run_import(data_root: Optional[str] = None) -> int:
    root = data_root or bis_data_root()
    index_path = os.path.join(root, "index.json")
    if not os.path.isfile(index_path):
        print(f"ERROR: missing index: {index_path}", file=sys.stderr)
        return 1

    index = _load_json(index_path)
    builds_meta: List[Dict[str, Any]] = list(index.get("builds") or [])

    with session_scope() as session:
        for entry in builds_meta:
            csr = entry.get("class_spec_role")
            rel = entry.get("file")
            if not csr or not rel:
                print(f"SKIP entry without class_spec_role/file: {entry}", file=sys.stderr)
                continue
            path = os.path.join(root, rel)
            if not os.path.isfile(path):
                print(f"SKIP missing file: {path}", file=sys.stderr)
                continue
            try:
                payload = _load_json(path)
                _import_build_payload(session, payload, csr)
                print(f"OK {csr}")
            except Exception as e:
                print(f"ERROR {csr}: {e}", file=sys.stderr)
                raise

    print(f"Imported {len(builds_meta)} builds from {root}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Import Wowhead BIS JSON into SQLite.")
    p.add_argument(
        "--data-root",
        default=None,
        help="Override BIS_DATA_ROOT (default: env or data/wowhead/bis)",
    )
    args = p.parse_args()
    # Ensure engine uses current DATABASE_URL
    get_engine()
    return run_import(data_root=args.data_root)


if __name__ == "__main__":
    raise SystemExit(main())
