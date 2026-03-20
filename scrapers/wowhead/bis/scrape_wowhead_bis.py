from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional

import requests

from .models import BisGearBuild, GuideMetadata, utc_now_iso
from .wowhead_parser import (
    parse_bis_gear_page,
    parse_class_page_metadata,
    parse_featured_guides,
    parse_featured_guides_all_classes,
    parse_guide_to_bis_url,
)


WOWHEAD_BASE = "https://www.wowhead.com"


def _requests_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": "wowhead-bis-scraper/0.1 (python requests; educational)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
    )
    return s


def fetch_html(session: requests.Session, url: str, *, timeout_s: int = 30) -> str:
    """
    Minimal retry/backoff; keep it conservative to avoid hammering Wowhead.
    """
    last_exc: Optional[Exception] = None
    for attempt in range(1, 4):
        try:
            resp = session.get(url, timeout=timeout_s)
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 * attempt)
                continue
            resp.raise_for_status()
            return resp.text
        except Exception as e:  # noqa: BLE001
            last_exc = e
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Failed to fetch {url}") from last_exc


def class_anchor_from_class_slug(class_slug: str) -> str:
    # death-knight -> deathknight (wowhead anchor style)
    return "".join(ch for ch in class_slug if ch.isalnum())


def json_dump(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def build_output_paths(base_dir: str, class_slug: str, spec_slug: str, role: str) -> str:
    """
    data/wowhead/bis/<class_slug>/<spec_slug>_<role>.json
    """
    out_dir = os.path.join(base_dir, class_slug)
    fname = f"{spec_slug}_{role}.json".replace("/", "_").replace("-", "_")
    return os.path.join(out_dir, fname)


def scrape_class(
    *,
    class_slug: str,
    base_dir: str,
    session: requests.Session,
    sleep_s: float = 1.0,
    only_featured: bool = True,
    featured_seeds: Optional[List[Dict[str, str]]] = None,
) -> List[Dict[str, Any]]:
    class_anchor = class_anchor_from_class_slug(class_slug)

    class_page_url = f"{WOWHEAD_BASE}/guides/classes/{class_slug}"

    os.makedirs(base_dir, exist_ok=True)

    index: Dict[str, Any] = {"class_slug": class_slug, "builds": [], "retrieved_at": utc_now_iso()}

    if featured_seeds is None:
        featured_url = f"{WOWHEAD_BASE}/guides/classes#{class_anchor}"
        featured_html = fetch_html(session, featured_url)
        featured_seeds = parse_featured_guides(featured_html, class_anchor=class_anchor)

    # Fetch class page metadata once, because it's referenced by all featured builds.
    class_meta_html = fetch_html(session, class_page_url)
    metadata_map = parse_class_page_metadata(class_meta_html, class_url=class_page_url)

    # If Wowhead adds/removes featured guides, we keep the list dynamic.
    for seed in featured_seeds:
        guide_url = seed["guide_url"]
        bis_gear_url: str = ""

        guide_html = fetch_html(session, guide_url)
        bis_gear_url = parse_guide_to_bis_url(guide_html, guide_url=guide_url)

        guide_metadata = metadata_map.get(guide_url, GuideMetadata(guide_url=guide_url))

        # Enrichissement: l'extension est souvent dans le <title>:
        # "Unholy Death Knight DPS Guide - Midnight - Wowhead"
        if not guide_metadata.expansion:
            m = re.search(r"<title>.*?-\s*([^<]+?)\s*-\s*Wowhead", guide_html, flags=re.I | re.S)
            expansion = m.group(1).strip() if m else None
            if expansion:
                guide_metadata = GuideMetadata(
                    title=guide_metadata.title,
                    category=guide_metadata.category,
                    author=guide_metadata.author,
                    rating=guide_metadata.rating,
                    comments=guide_metadata.comments,
                    expansion=expansion,
                    guide_url=guide_metadata.guide_url,
                )

        bis_html = fetch_html(session, bis_gear_url)
        bis_gear = parse_bis_gear_page(bis_html, bis_gear_url=bis_gear_url)

        build = {
            "class_slug": class_slug,
            "class_anchor": class_anchor,
            "spec_slug": seed.get("spec_slug"),
            "spec_label": seed.get("spec_label"),
            "role": seed.get("role"),
            "class_spec_role": seed.get("class_spec_role"),
            "guide_url": guide_url,
            "bis_gear_url": bis_gear_url,
        }

        build_obj = BisGearBuild(
            build=build,
            guide_metadata=guide_metadata,
            bis_gear=bis_gear,
            retrieved_at=utc_now_iso(),
        )

        out_path = build_output_paths(
            base_dir,
            class_slug,
            spec_slug=str(seed.get("spec_slug") or ""),
            role=str(seed.get("role") or "unknown"),
        )
        json_dump(out_path, build_obj.to_json_dict())
        index["builds"].append(
            {
                "class_spec_role": seed.get("class_spec_role"),
                "spec_slug": seed.get("spec_slug"),
                "spec_label": seed.get("spec_label"),
                "role": seed.get("role"),
                "guide_url": guide_url,
                "bis_gear_url": bis_gear_url,
                "file": os.path.relpath(out_path, base_dir),
            }
        )

        time.sleep(sleep_s)

    class_index_path = os.path.join(base_dir, class_slug, "index.json")
    json_dump(class_index_path, index)
    return index["builds"]


def scrape_all_featured_classes(
    *,
    base_dir: str,
    session: requests.Session,
    sleep_s: float = 1.0,
) -> int:
    featured_list_url = f"{WOWHEAD_BASE}/guides/classes#deathknight"
    featured_list_html = fetch_html(session, featured_list_url)
    all_seeds = parse_featured_guides_all_classes(featured_list_html)

    by_class: Dict[str, List[Dict[str, str]]] = {}
    for seed in all_seeds:
        by_class.setdefault(seed["class_slug"], []).append(seed)

    global_index: Dict[str, Any] = {"retrieved_at": utc_now_iso(), "builds": []}

    for class_slug in sorted(by_class.keys()):
        class_builds = scrape_class(
            class_slug=class_slug,
            base_dir=base_dir,
            session=session,
            sleep_s=sleep_s,
            featured_seeds=by_class[class_slug],
        )

        # Merge: add file path and URLs already present in per-build entries.
        for b in class_builds:
            global_index["builds"].append(b)

    json_dump(os.path.join(base_dir, "index.json"), global_index)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Scrape Wowhead BIS gear tables into JSON.")
    parser.add_argument("--class-slug", default="death-knight", help="Wowhead class slug (ex: death-knight).")
    parser.add_argument("--out-dir", default="data/wowhead/bis", help="Output directory for JSON.")
    parser.add_argument("--sleep-s", type=float, default=1.0, help="Sleep between builds.")
    parser.add_argument("--all-classes", action="store_true", help="Scrape all featured classes.")
    args = parser.parse_args(argv)

    session = _requests_session()
    try:
        if args.all_classes:
            return scrape_all_featured_classes(base_dir=args.out_dir, session=session, sleep_s=args.sleep_s)
        scrape_class(class_slug=args.class_slug, base_dir=args.out_dir, session=session, sleep_s=args.sleep_s)
    except Exception as e:  # noqa: BLE001
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

