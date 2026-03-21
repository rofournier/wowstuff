#!/usr/bin/env python3
"""
Import Wowhead BIS JSON dataset (index + per-build files) into SQLite.

Usage:
  DATABASE_URL=sqlite:///./data/bis.db \\
  BIS_DATA_ROOT=data/wowhead/bis \\
  python scripts/import_wowhead_bis.py

Lance automatiquement alembic upgrade head (sauf --skip-migrations), pour que
docker compose run ... python scripts/import_wowhead_bis.py fonctionne sans
rescraper après une erreur.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Repo root (…/wowstuff)
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import database_url
from app.models import Base, BisItem, BisVariant, Build, Role, Spec, WowClass


def run_migrations() -> None:
    """
    Applique Alembic jusqu'à head. Obligatoire quand ce script est lancé via
    `docker compose run ...` (sans le CMD du Dockerfile qui fait déjà alembic).
    Idempotent : safe à chaque import.
    """
    ini = _ROOT / "alembic.ini"
    if not ini.is_file():
        raise FileNotFoundError(f"Missing Alembic config: {ini}")
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(ini))
    cfg.set_main_option("sqlalchemy.url", database_url())
    command.upgrade(cfg, "head")


def ensure_schema(*, skip_migrations: bool) -> None:
    """
    1) Alembic upgrade (sauf si skip)
    2) create_all sur le **même** engine que l'app — évite les écarts où Alembic
       écrit un fichier SQLite et l'engine importé trop tôt en utilisait un autre.
    """
    if not skip_migrations:
        print("==> alembic upgrade head", file=sys.stderr)
        run_migrations()

    # Import engine **après** les migrations pour que DATABASE_URL soit cohérent
    # et qu'un seul fichier SQLite soit utilisé.
    from app.db.session import engine

    Base.metadata.create_all(bind=engine)
    print(f"==> tables OK ({database_url()})", file=sys.stderr)


def _title_case_slug(slug: str) -> str:
    return " ".join(p.capitalize() for p in slug.replace("-", " ").split())


def _class_slug_from_file(rel_path: str) -> str:
    """death-knight/blood_tank.json -> death-knight"""
    return rel_path.split("/", 1)[0].strip()


def import_dataset(session: Session, data_root: Path) -> None:
    index_path = data_root / "index.json"
    if not index_path.is_file():
        raise FileNotFoundError(f"Missing index: {index_path}")

    with open(index_path, "r", encoding="utf-8") as f:
        index = json.load(f)

    global_retrieved = index.get("retrieved_at")
    index_retrieved_at: datetime | None = None
    if isinstance(global_retrieved, str):
        try:
            index_retrieved_at = datetime.fromisoformat(global_retrieved.replace("Z", "+00:00"))
        except ValueError:
            index_retrieved_at = None

    builds_entries = index.get("builds", [])
    for entry in builds_entries:
        rel_file = entry.get("file")
        if not rel_file:
            continue
        class_slug = _class_slug_from_file(rel_file)
        spec_slug = (entry.get("spec_slug") or "").strip().lower()
        role_slug = (entry.get("role") or "").strip().lower()
        if not spec_slug or not role_slug:
            continue

        json_path = data_root / rel_file
        if not json_path.is_file():
            print(f"SKIP missing file: {json_path}", file=sys.stderr)
            continue

        with open(json_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        build_block = payload.get("build") or {}
        guide_meta = payload.get("guide_metadata") or {}
        bis_gear = payload.get("bis_gear") or {}
        retrieved = payload.get("retrieved_at") or global_retrieved

        wow_class = session.execute(select(WowClass).where(WowClass.slug == class_slug)).scalar_one_or_none()
        if wow_class is None:
            wow_class = WowClass(slug=class_slug, name=_title_case_slug(class_slug))
            session.add(wow_class)
            session.flush()

        spec = session.execute(
            select(Spec).where(Spec.class_id == wow_class.id, Spec.slug == spec_slug)
        ).scalar_one_or_none()
        if spec is None:
            spec = Spec(
                class_id=wow_class.id,
                slug=spec_slug,
                label=entry.get("spec_label") or build_block.get("spec_label"),
            )
            session.add(spec)
            session.flush()

        role = session.execute(select(Role).where(Role.slug == role_slug)).scalar_one_or_none()
        if role is None:
            role = Role(slug=role_slug)
            session.add(role)
            session.flush()

        b = session.execute(
            select(Build).where(Build.spec_id == spec.id, Build.role_id == role.id)
        ).scalar_one_or_none()

        guide_json = json.dumps(guide_meta, ensure_ascii=False) if guide_meta else None
        retrieved_at: datetime | None = None
        if isinstance(retrieved, str):
            try:
                retrieved_at = datetime.fromisoformat(retrieved.replace("Z", "+00:00"))
            except ValueError:
                retrieved_at = None

        if b is None:
            b = Build(
                spec_id=spec.id,
                role_id=role.id,
                guide_url=entry.get("guide_url") or build_block.get("guide_url"),
                bis_gear_url=entry.get("bis_gear_url") or build_block.get("bis_gear_url"),
                retrieved_at=retrieved_at or index_retrieved_at,
                guide_metadata_json=guide_json,
            )
            session.add(b)
            session.flush()
        else:
            b.guide_url = entry.get("guide_url") or build_block.get("guide_url")
            b.bis_gear_url = entry.get("bis_gear_url") or build_block.get("bis_gear_url")
            b.retrieved_at = retrieved_at or index_retrieved_at or b.retrieved_at
            b.guide_metadata_json = guide_json

        # Replace variants + items for this build
        session.execute(delete(BisVariant).where(BisVariant.build_id == b.id))
        session.flush()

        variants = bis_gear.get("variants") or []
        for order, v in enumerate(variants):
            vname = v.get("variant_name") or f"variant_{order}"
            bv = BisVariant(build_id=b.id, sort_order=order, variant_name=vname)
            session.add(bv)
            session.flush()

            items_by_slot = v.get("items_by_slot") or {}
            for slot_name, items in items_by_slot.items():
                for it in items or []:
                    bi = BisItem(
                        variant_id=bv.id,
                        slot_name=slot_name,
                        item_name=it.get("item_name") or "",
                        source=it.get("source"),
                        item_url=it.get("item_url"),
                        item_id=it.get("item_id"),
                        item_image_url=it.get("item_image_url"),
                    )
                    session.add(bi)

    session.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Wowhead BIS JSON into SQLite.")
    parser.add_argument(
        "--data-root",
        default=os.environ.get("BIS_DATA_ROOT", "data/wowhead/bis"),
        help="Directory with index.json and class folders",
    )
    parser.add_argument(
        "--skip-migrations",
        action="store_true",
        help="Ne pas lancer alembic upgrade (schéma déjà à jour).",
    )
    args = parser.parse_args()
    data_root = Path(args.data_root).resolve()
    print(f"DATABASE_URL={database_url()}", file=sys.stderr)
    print(f"BIS_DATA_ROOT={data_root}", file=sys.stderr)

    ensure_schema(skip_migrations=args.skip_migrations)

    from app.db.session import SessionLocal

    session = SessionLocal()
    try:
        import_dataset(session, data_root)
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

    print("Import OK.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
