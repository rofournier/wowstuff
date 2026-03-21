from __future__ import annotations

import re
from typing import Dict, List, Optional

from bs4 import BeautifulSoup

from .models import BisItem, BisVariant, GuideMetadata, bis_item_to_json_dict


def _text(el) -> str:
    if el is None:
        return ""
    return " ".join(el.get_text(" ", strip=True).split())


def _abs_url(base_url: str, href: str) -> str:
    if not href:
        return ""
    if href.startswith("http://") or href.startswith("https://"):
        return href
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        from urllib.parse import urljoin

        return urljoin(base_url, href)
    from urllib.parse import urljoin

    return urljoin(base_url + "/", href)


def parse_featured_guides(html: str, *, class_anchor: str) -> List[Dict[str, str]]:
    """
    Parse the featured guides section from:
      https://www.wowhead.com/guides/classes#<class_anchor>
    and return seeds for each featured spec.
    """
    soup = BeautifulSoup(html, "lxml")
    out: List[Dict[str, str]] = []

    def normalize(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", s.lower())

    target_norm = normalize(class_anchor)

    # Locate the specific class section by its <h2><span> label.
    target_span = None
    for span in soup.select("h2.heading-size-2 span"):
        if normalize(span.get_text(" ", strip=True)) == target_norm:
            target_span = span
            break

    if not target_span:
        # Fallback (best-effort): parse first featured section.
        featured_root = soup.select_one(".guide-list-featured-guides-links")
        if not featured_root:
            return out
        anchors = featured_root.select("a.guide-list-featured-guides-links-link")
    else:
        h2 = target_span.find_parent("h2")
        links_div = h2.find_next("div", class_="guide-list-featured-guides-links") if h2 else None
        if not links_div:
            return out
        anchors = links_div.select("a.guide-list-featured-guides-links-link")

    for a in anchors:
        spec_label = _text(a)
        href = a.get("href") or ""
        guide_url = _abs_url("https://www.wowhead.com", href)

        # Infer spec_slug and role from url path.
        # /guide/classes/<class_slug>/<spec_slug>/overview-pve-<role>
        m = re.search(r"/guide/classes/[^/]+/([^/]+)/overview-pve-(dps|tank|healer|heal)", guide_url)
        if m:
            spec_slug = m.group(1)
            role = m.group(2)
        else:
            parts = guide_url.strip("/").split("/")
            spec_slug = parts[-2] if len(parts) >= 2 else ""
            role = "unknown"

        class_spec_role = f"{class_anchor}_{spec_slug}_{role}".replace("-", "_").lower()
        out.append(
            {
                "spec_label": spec_label,
                "guide_url": guide_url,
                "spec_slug": spec_slug,
                "role": role,
                "class_spec_role": class_spec_role,
            }
        )

    return out


def parse_featured_guides_all_classes(html: str) -> List[Dict[str, str]]:
    """
    Extract all featured guide links from:
      https://www.wowhead.com/guides/classes#<anything>

    Returns seeds grouped by class/spec/role derived from the href:
      /guide/classes/<class_slug>/<spec_slug>/overview-pve-(dps|tank)
    """
    soup = BeautifulSoup(html, "lxml")
    out: List[Dict[str, str]] = []

    for a in soup.select("a.guide-list-featured-guides-links-link[href^='/guide/classes/']"):
        spec_label = _text(a)
        href = a.get("href") or ""

        m = re.search(r"/guide/classes/([^/]+)/([^/]+)/overview-pve-(dps|tank|healer|heal)", href)
        if not m:
            continue

        class_slug = m.group(1)
        spec_slug = m.group(2)
        role = m.group(3)

        guide_url = _abs_url("https://www.wowhead.com", href)
        class_spec_role = f"{class_slug}_{spec_slug}_{role}".replace("-", "_").lower()

        out.append(
            {
                "class_slug": class_slug,
                "spec_label": spec_label,
                "guide_url": guide_url,
                "spec_slug": spec_slug,
                "role": role,
                "class_spec_role": class_spec_role,
            }
        )

    return out


def parse_guide_to_bis_url(guide_html: str, *, guide_url: str) -> str:
    """
    Extract the "Best-in-Slot Gear" URL from a guide page.
    Fallback: transform .../overview-* into .../bis-gear
    """
    soup = BeautifulSoup(guide_html, "lxml")

    # Search for the BIS button link.
    # Example:
    # <a class="wh-button" href="https://www.wowhead.com/guide/.../bis-gear">Best-in-Slot Gear</a>
    for a in soup.select("a.wh-button[href]"):
        label = _text(a)
        if "best-in-slot gear" in label.lower():
            href = a.get("href") or ""
            return _abs_url("https://www.wowhead.com", href)

    # Fallback
    # /guide/classes/death-knight/unholy/overview-pve-dps
    # -> /guide/classes/death-knight/unholy/bis-gear
    bis_url = re.sub(r"/overview-[a-z0-9-]+$", "/bis-gear", guide_url)
    if bis_url == guide_url:
        # Another fallback pattern: replace /overview-* segment
        bis_url = re.sub(r"/overview-[a-z0-9-]+", "/bis-gear", guide_url)
    return bis_url


def parse_class_page_metadata(html: str, *, class_url: str) -> Dict[str, GuideMetadata]:
    """
    Parse https://www.wowhead.com/guides/classes/<class_slug>
    and build map: guide_url -> metadata.
    """
    soup = BeautifulSoup(html, "lxml")
    out: Dict[str, GuideMetadata] = {}

    anchors = soup.select("a[href^='/guide/classes/']")
    for a in anchors:
        href = a.get("href") or ""
        guide_url = _abs_url("https://www.wowhead.com", href)
        if not guide_url:
            continue

        title = _text(a) or None

        # Try a table row parsing if the guide entry lives in a <tr>.
        row = a.find_parent("tr")
        category = None
        author = None
        rating = None
        comments = None
        expansion = None

        if row:
            cells = row.find_all(["td", "th"], recursive=False)
            # Expected order (from header):
            # Title | Category | Author | Rating | Comments | Expansion
            if len(cells) >= 5:
                category = _text(cells[1]) if len(cells) > 1 else None
                author = _text(cells[2]) if len(cells) > 2 else None
                rating_text = _text(cells[3]) if len(cells) > 3 else ""
                m = re.search(r"\b(\d+(?:\.\d+)?)\b", rating_text)
                rating = m.group(1) if m else None
                comments = _text(cells[4]) if len(cells) > 4 else None
                expansion = _text(cells[5]) if len(cells) > 5 else None
        else:
            # Fallback: parse from surrounding container text.
            # This is less reliable but keeps the scraper useful when markup changes.
            container = a.find_parent(["div", "li"])
            row_text = _text(container) if container else ""

            # Author: commonly appears right after category on the list.
            author_match = re.search(r"\bClasses\b\s+([^()]+?)\s+\(out of\b", row_text, flags=re.I)
            if author_match:
                author = author_match.group(1).strip()

            rating_match = re.search(r"\(out of\s+\d+\s+votes\)\s+(\d+(?:\.\d+)?)", row_text, flags=re.I)
            if rating_match:
                rating = rating_match.group(1)

            # Expansion: often last token in the row text for these entries.
            # Keep it best-effort with a small cleanup.
            expansion = None

        out[guide_url] = GuideMetadata(
            title=title,
            category=category,
            author=author,
            rating=rating,
            comments=comments,
            expansion=expansion,
            guide_url=guide_url,
        )

    return out


def parse_bis_gear_page(html: str, *, bis_gear_url: str) -> Dict[str, object]:
    """
    Parse the BIS gear tables from /bis-gear pages.

    For now this is a stub returning empty structures, because the HTML
    structure can vary and we need to validate against a real fetch.
    """
    soup = BeautifulSoup(html, "lxml")

    def infer_variant_name(table) -> str:
        for el in table.find_all_previous(["h2", "h3", "h4"], limit=6):
            txt = _text(el)
            if not txt:
                continue
            low = txt.lower()
            if "best-in-slot" in low:
                continue
            if "slot" in low and "item" in low and "source" in low:
                continue
            return txt
        return "default"

    def parse_item_id(item_url: str) -> Optional[int]:
        if not item_url:
            return None
        m = re.search(r"[?&]item=(\d+)", item_url)
        if m:
            return int(m.group(1))
        # Wowhead often uses /item=<id>/<slug>
        m = re.search(r"/item=(\d+)", item_url)
        if m:
            return int(m.group(1))
        m = re.search(r"item=(\d+)", item_url)
        if m:
            return int(m.group(1))
        m = re.search(r"/item/(\d+)", item_url)
        if m:
            return int(m.group(1))
        m = re.search(r"itemId=(\d+)", item_url)
        if m:
            return int(m.group(1))
        return None

    item_shortcode_re = re.compile(r"\[item=(\d+)")
    item_name_cache: Dict[int, Optional[str]] = {}
    item_image_cache: Dict[int, Optional[str]] = {}

    def extract_item_id_from_cell(cell_html: str) -> Optional[int]:
        m = item_shortcode_re.search(cell_html)
        if not m:
            return None
        return int(m.group(1))

    def extract_item_name(item_id: int) -> Optional[str]:
        if item_id in item_name_cache:
            return item_name_cache[item_id]

        # Wowhead stores item metadata in an embedded JS blob:
        # {"249343":{"name_enus":"Gaze of the Alnseer", ...}}
        # We'll extract name_enus from the big blob with a targeted regex.
        m = re.search(rf'"{item_id}"\s*:\s*\{{"name_enus":"([^"]*)"', html)
        name = m.group(1) if m else None
        item_name_cache[item_id] = name
        return name

    def extract_item_image_url(item_id: int) -> Optional[str]:
        if item_id in item_image_cache:
            return item_image_cache[item_id]

        # Gatherer entry contains something like:
        #   "249277": {"icon":"inv_mace_2h_raidmidnight_d_01", ...}
        m = re.search(rf'"{item_id}"\s*:\s*\{{[^}}]*"icon"\s*:\s*"([^"]+)"', html, flags=re.S)
        icon = m.group(1) if m else None
        if not icon:
            item_image_cache[item_id] = None
            return None

        # Validate quickly: tiny icons are usually served as .gif
        # (e.g. inv_mace_... -> .../tiny/inv_mace_....gif)
        item_image_url = f"https://wow.zamimg.com/images/wow/icons/tiny/{icon}.gif"
        item_image_cache[item_id] = item_image_url
        return item_image_url

    # Find tables with header containing Slot/Item/Source.
    # On Wowhead, the header row is sometimes made of <td> (not <th>).
    tables = []
    for table in soup.find_all("table"):
        first_tr = table.find("tr")
        if not first_tr:
            continue
        first_cells = [_text(c).lower() for c in first_tr.find_all(["td", "th"])]
        if len(first_cells) < 3:
            continue
        if first_cells[0].startswith("slot") and first_cells[1].startswith("item") and first_cells[2].startswith("source"):
            tables.append(table)

    variants_out: List[Dict[str, object]] = []
    for table in tables:
        variant_name = infer_variant_name(table)
        items_by_slot: Dict[str, List[BisItem]] = {}

        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 3:
                continue

            slot = _text(tds[0]) or ""
            if not slot:
                continue
            if slot.lower() == "slot":
                # Header row (Slot/Item/Source)
                continue

            item_cell = tds[1]
            source = _text(tds[2]) or None

            item_a = item_cell.find("a", href=True)
            item_name = _text(item_a) if item_a else (_text(item_cell) or "")

            item_url = None
            item_id = None
            if item_a:
                item_url = _abs_url("https://www.wowhead.com", item_a.get("href", ""))
                item_id = parse_item_id(item_url)

            # Wowhead can render item cells using bracket shortcodes like:
            #   [item=49802 bonus=...]
            # In that case, BeautifulSoup often shows a placeholder like "]".
            # We recover item_id from the shortcode and then look up name_enus
            # from the embedded Gatherer data present in the page HTML.
            if (not item_name) or item_name.strip() == "]":
                cell_html = item_cell.decode_contents()
                if not item_id:
                    item_id = extract_item_id_from_cell(cell_html)
                if item_id and (not item_name or item_name.strip() == "]"):
                    item_name = extract_item_name(item_id) or item_name

            if item_id and not item_url:
                # Fallback canonical item URL (slug not always present for shortcode-only rows).
                item_url = f"https://www.wowhead.com/item={item_id}"

            if not item_name or item_name.strip() == "]":
                continue

            item_image_url = extract_item_image_url(item_id) if item_id else None
            items_by_slot.setdefault(slot, []).append(
                BisItem(
                    item_name=item_name,
                    source=source,
                    item_url=item_url,
                    item_id=item_id,
                    item_image_url=item_image_url,
                )
            )

        variants_out.append(
            {
                "variant_name": variant_name,
                "items_by_slot": {
                    slot: [bis_item_to_json_dict(item) for item in items]
                    for slot, items in items_by_slot.items()
                },
            }
        )

    # Fallback for pages where the item column uses Wowhead bracket shortcodes.
    # In that case BeautifulSoup often returns a placeholder like `]` and we must
    # recover item_id/source by regex from the raw HTML, then lookup name_enus.
    def _is_invalid_item(it: object) -> bool:
        if isinstance(it, BisItem):
            name = str(it.item_name or "").strip()
            return it.item_id is None or (bool(name) and "]" in name)
        d = it  # type: Dict[str, object]
        name = str(d.get("item_name") or "").strip()
        return d.get("item_id") is None or (bool(name) and "]" in name)

    any_missing = False
    for v in variants_out:
        items_by_slot = v.get("items_by_slot", {})  # type: ignore[assignment]
        if not items_by_slot:
            any_missing = True
            break
        for _slot, items in items_by_slot.items():
            for it in items:
                if _is_invalid_item(it):
                    any_missing = True
                    break
            if any_missing:
                break
        if any_missing:
            break

    if any_missing:
        # Wowhead escapes slashes like `[\/td]` in these shortcodes, so we allow
        # an optional backslash before `/` in closing tags.
        bracket_row_re = re.compile(
            r"\[tr\]\[td\](?P<slot>[^\[]+?)\[\\?\/td\]\[td\]\[item=(?P<item_id>\d+)[^\]]*\]\[\\?\/td\]\[td\]"
            r"(?:\[url guide=\d+\](?P<source>[^\[]*?)\[\\?\/url\]|\s*(?P<source2>[^\[]*?))\[\s*\\?\/td\]\[\\?\/tr\]",
            re.S,
        )
        bracket_rows = bracket_row_re.findall(html)
        # findall with named groups returns list of tuples; build mapping ourselves
        # Format: (slot, item_id, source, source2)
        slot_to_items: Dict[str, List[Dict[str, object]]] = {}
        for r in bracket_rows:
            # tuple order matches group insertion in regex
            slot = (r[0] or "").strip()
            item_id = int(r[1])
            src = (r[2] or r[3] or "").strip() or None
            if not slot:
                continue
            item_name = extract_item_name(item_id) or ""
            item_url = f"https://www.wowhead.com/item={item_id}"
            item_image_url = extract_item_image_url(item_id)
            slot_to_items.setdefault(slot, []).append(
                bis_item_to_json_dict(
                    BisItem(
                        item_name=item_name,
                        source=src,
                        item_url=item_url,
                        item_id=item_id,
                        item_image_url=item_image_url,
                    )
                )
            )

        # Override only slots we can recover.
        for v in variants_out:
            items_by_slot = v.get("items_by_slot", {})  # type: ignore[assignment]
            for slot, items in slot_to_items.items():
                # On overwrite volontairement: ces slots étaient manquants/invalides
                # (ex: item_name="]") dans le parsing DOM.
                items_by_slot[slot] = items

        # Second pass: handle cases like `Weapons (1h)` where the item cell contains
        # multiple bracket item shortcodes wrapped in additional tags (e.g. [color=...]).
        # In that case, the strict bracket_row_re above might not match, leaving
        # item_id/name placeholders behind.

        def extract_item_ids_for_slot(slot_label: str) -> List[int]:
            slot_esc = re.escape(slot_label)
            # Match a single bracket-encoded row:
            # [tr][td]<slot>[/td][td]<itemcell>[/td][td]<sourcecell>[/td][/tr]
            row_re = re.compile(
                r"\[tr\]\[td\]"
                + slot_esc
                + r"\[\\?\/td\]\[td\](?P<itemcell>.*?)\[\\?\/td\]\[td\](?P<sourcecell>.*?)\[\\?\/td\]\[\\?\/tr\]",
                re.S,
            )
            m = row_re.search(html)
            if not m:
                return []
            itemcell = m.group("itemcell")
            return [int(x) for x in re.findall(r"\[item=(\d+)", itemcell)]

        for v in variants_out:
            items_by_slot = v.get("items_by_slot", {})  # type: ignore[assignment]
            for slot, items in list(items_by_slot.items()):
                if not items:
                    continue
                if any(_is_invalid_item(it) for it in items):
                    source = items[0].get("source")  # type: ignore[assignment]
                    item_ids = extract_item_ids_for_slot(slot)
                    if not item_ids:
                        continue
                    items_by_slot[slot] = [
                        bis_item_to_json_dict(
                            BisItem(
                                item_name=extract_item_name(item_id) or "",
                                source=source,
                                item_url=f"https://www.wowhead.com/item={item_id}",
                                item_id=item_id,
                                item_image_url=extract_item_image_url(item_id),
                            )
                        )
                        for item_id in item_ids
                    ]

    return {"variants": variants_out}

