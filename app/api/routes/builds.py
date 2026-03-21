from __future__ import annotations

import json
from typing import List, Union

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ...db.models import Build, Role, Spec, WowClass
from ...db.session import get_db
from ...services.bis_payload import (
    build_payload_from_orm,
    build_summary_from_orm,
    eager_build_options,
    normalize_role_param,
    normalize_slug,
)
from ..schemas import BuildPayload, BuildSummary, SpecDisambiguation, SpecRoleOption

router = APIRouter(prefix="/api/v1", tags=["builds"])


def _load_build_full(session: Session, build_id: int) -> Build | None:
    q = (
        select(Build)
        .where(Build.id == build_id)
        .options(*eager_build_options())
    )
    return session.execute(q).scalar_one_or_none()


@router.get("/builds", response_model=List[BuildSummary])
def list_all_builds(session: Session = Depends(get_db)) -> List[BuildSummary]:
    q = (
        select(Build)
        .join(Spec)
        .join(WowClass)
        .join(Role)
        .options(
            selectinload(Build.spec).selectinload(Spec.wow_class),
            selectinload(Build.role),
        )
        .order_by(WowClass.slug, Spec.slug, Role.code)
    )
    rows = session.execute(q).scalars().all()
    return [build_summary_from_orm(b) for b in rows]


@router.get("/builds/{class_slug}", response_model=List[BuildSummary])
def list_builds_for_class(class_slug: str, session: Session = Depends(get_db)) -> List[BuildSummary]:
    cs = normalize_slug(class_slug)
    q = (
        select(Build)
        .join(Spec)
        .join(WowClass)
        .join(Role)
        .where(WowClass.slug == cs)
        .options(
            selectinload(Build.spec).selectinload(Spec.wow_class),
            selectinload(Build.role),
        )
        .order_by(Spec.slug, Role.code)
    )
    rows = session.execute(q).scalars().all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"Unknown class: {class_slug}")
    return [build_summary_from_orm(b) for b in rows]


@router.get(
    "/builds/{class_slug}/{spec_slug}",
    response_model=Union[BuildPayload, SpecDisambiguation],
)
def get_builds_for_spec(
    class_slug: str,
    spec_slug: str,
    session: Session = Depends(get_db),
) -> Union[BuildPayload, SpecDisambiguation]:
    cs = normalize_slug(class_slug)
    ss = normalize_slug(spec_slug)

    q = (
        select(Build)
        .join(Spec)
        .join(WowClass)
        .where(WowClass.slug == cs, Spec.slug == ss)
        .options(
            selectinload(Build.spec).selectinload(Spec.wow_class),
            selectinload(Build.role),
        )
    )
    builds = list(session.execute(q).scalars().all())
    if not builds:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown class/spec: {class_slug}/{spec_slug}",
        )

    if len(builds) == 1:
        b = _load_build_full(session, builds[0].id)
        if not b:
            raise HTTPException(status_code=404, detail="Build not found")
        return build_payload_from_orm(b)

    roles_opts: List[SpecRoleOption] = []
    spec_label = builds[0].spec.label
    for b in sorted(builds, key=lambda x: x.role.code):
        title = None
        if b.guide_metadata_json:
            try:
                meta = json.loads(b.guide_metadata_json)
                title = meta.get("title")
            except Exception:
                pass
        roles_opts.append(
            SpecRoleOption(
                role=b.role.code,
                class_spec_role=b.class_spec_role,
                guide_url=b.guide_url,
                bis_gear_url=b.bis_gear_url,
                title=title,
            )
        )
    return SpecDisambiguation(
        class_slug=cs,
        spec_slug=ss,
        spec_label=spec_label,
        roles=roles_opts,
    )


@router.get("/builds/{class_slug}/{spec_slug}/{role}", response_model=BuildPayload)
def get_build_detail(
    class_slug: str,
    spec_slug: str,
    role: str,
    session: Session = Depends(get_db),
) -> BuildPayload:
    cs = normalize_slug(class_slug)
    ss = normalize_slug(spec_slug)
    rc = normalize_role_param(role)

    q = (
        select(Build)
        .join(Spec)
        .join(WowClass)
        .join(Role)
        .where(WowClass.slug == cs, Spec.slug == ss, Role.code == rc)
    )
    build_row = session.execute(q).scalar_one_or_none()
    if not build_row:
        raise HTTPException(
            status_code=404,
            detail=f"No build for {class_slug}/{spec_slug}/{role}",
        )

    b = _load_build_full(session, build_row.id)
    if not b:
        raise HTTPException(status_code=404, detail="Build not found")
    return build_payload_from_orm(b)
