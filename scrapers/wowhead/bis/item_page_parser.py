"""
Parse Wowhead item HTML pages for tooltip / Gatherer JSON.

Sources:
  - g_items[id].tooltip_enus — HTML tooltip (first table = main stats, excludes set block in practice)
  - WH.Gatherer.addData(…, { "<id>": { "jsonequip": { sellprice, armor, … } } })
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from bs4 import Comment
from bs4 import BeautifulSoup

from .wowhead_parser import _text  # reuse


def format_sell_price(copper: int) -> str:
    g = copper // 10000
    s = (copper % 10000) // 100
    c = copper % 100
    return f"{g} {s:02d} {c:02d}"


def extract_tooltip_enus(html: str, item_id: int) -> Optional[str]:
    """
    Wowhead assigns a long JS string; regex backtracking can fail on very long lines.
    Scan from `g_items[id].tooltip_enus = "` with escape-aware closing quote.
    """
    marker = f"g_items[{item_id}].tooltip_enus = \""
    pos = html.find(marker)
    if pos == -1:
        return None
    i = pos + len(marker)
    out: List[str] = []
    while i < len(html):
        c = html[i]
        if c == "\\":
            if i + 1 < len(html):
                out.append(html[i + 1])
                i += 2
            else:
                i += 1
            continue
        if c == '"':
            return "".join(out)
        out.append(c)
        i += 1
    return None


def extract_gatherer_map(html: str) -> Optional[Dict[str, Any]]:
    m = re.search(r"WH\.Gatherer\.addData\(\s*\d+\s*,\s*\d+\s*,\s*", html)
    if not m:
        return None
    start = m.end()
    while start < len(html) and html[start] in " \t\n\r":
        start += 1
    try:
        decoder = json.JSONDecoder()
        obj, _ = decoder.raw_decode(html, start)
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


_SET_SKIP = re.compile(
    r"item-set=|\(\s*\d+\s*/\s*\d+\s*\)|tier\s+set|set bonus",
    re.I,
)


def _collapse_plus_lines(lines: List[str]) -> List[str]:
    """Wowhead splits e.g. +<!--rtg32-->4 into separate '+' and '4 …' lines."""
    out: List[str] = []
    i = 0
    while i < len(lines):
        if lines[i] == "+" and i + 1 < len(lines):
            out.append("+" + lines[i + 1].strip())
            i += 2
        else:
            out.append(lines[i])
            i += 1
    return out


def _parse_first_tooltip_table(tooltip_html: str) -> Dict[str, Any]:
    """Outer first <table> only (nested slot/armor table stays inside <td>)."""
    out: Dict[str, Any] = {
        "item_level": None,
        "bind_text": None,
        "inventory_slot": None,
        "armor_type": None,
        "armor": None,
        "stats_lines": [],
        "durability_text": None,
        "required_classes": None,
    }
    stats_lines: List[str] = []

    soup = BeautifulSoup(tooltip_html, "lxml")
    outer = soup.find("table")
    if not outer:
        return out
    td = outer.find("td")
    if not td:
        return out

    for c in td.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()

    classes_div = td.find("div", class_=lambda x: x and "wowhead-tooltip-item-classes" in str(x))
    if classes_div:
        raw = _text(classes_div)
        out["required_classes"] = raw.replace("Classes:", "").strip() or None
        classes_div.decompose()

    inner = td.find("table")
    if inner:
        tr = inner.find("tr")
        if tr:
            cells = tr.find_all(["td", "th"])
            if len(cells) >= 2:
                out["inventory_slot"] = _text(cells[0]) or None
                out["armor_type"] = _text(cells[1]) or None
        inner.decompose()

    for b in td.find_all("b"):
        b.decompose()

    for br in td.find_all("br"):
        br.replace_with("\n")

    blob = td.get_text("\n", strip=True)
    m_ilvl = re.search(r"Item Level\s*(\d+)", blob, re.I)
    if m_ilvl:
        out["item_level"] = int(m_ilvl.group(1))

    lines = [ln.strip() for ln in blob.split("\n") if ln.strip()]
    lines = _collapse_plus_lines(lines)

    prev_was_item_level = False
    for ln in lines:
        if re.match(r"^Item Level$", ln, re.I):
            prev_was_item_level = True
            continue
        if prev_was_item_level and re.match(r"^\d+$", ln):
            prev_was_item_level = False
            if out.get("item_level") is None:
                out["item_level"] = int(ln)
            continue
        prev_was_item_level = False
        m = re.match(r"Item Level\s*(\d+)", ln, re.I)
        if m:
            out["item_level"] = int(m.group(1))
            continue
        if re.match(r"^Binds\b", ln, re.I):
            out["bind_text"] = ln
            continue
        m = re.match(r"^(\d+)\s+Armor\s*$", ln, re.I)
        if m:
            out["armor"] = int(m.group(1))
            stats_lines.append(ln)
            continue
        if re.match(r"^Durability\b", ln, re.I):
            out["durability_text"] = ln
            continue
        if _SET_SKIP.search(ln):
            continue
        if ln.lower().startswith("classes:"):
            continue
        stats_lines.append(ln)

    out["stats_lines"] = stats_lines
    return out


def _parse_requires_level_second_table(tooltip_html: str) -> Optional[int]:
    if "</table>" not in tooltip_html:
        return None
    rest = tooltip_html.split("</table>", 1)[1]
    m = re.search(r"Requires Level\s*(\d+)", rest, re.I)
    if m:
        return int(m.group(1))
    return None


def parse_item_page(html: str, item_id: int) -> Dict[str, Any]:
    """
    Return flat dict for JSON / DB (None for missing fields).
    """
    result: Dict[str, Any] = {
        "item_level": None,
        "bind_text": None,
        "inventory_slot": None,
        "armor_type": None,
        "armor": None,
        "stats_text": None,
        "durability_text": None,
        "required_classes": None,
        "required_level": None,
        "sell_price": None,
    }

    thtml = extract_tooltip_enus(html, item_id)
    if thtml:
        first = _parse_first_tooltip_table(thtml)
        for k in (
            "item_level",
            "bind_text",
            "inventory_slot",
            "armor_type",
            "armor",
            "durability_text",
            "required_classes",
        ):
            if first.get(k) is not None:
                result[k] = first[k]
        rl = _parse_requires_level_second_table(thtml)
        if rl is not None:
            result["required_level"] = rl
        slines = first.get("stats_lines") or []
        slines = [s for s in slines if s and not _SET_SKIP.search(s)]
        if slines:
            result["stats_text"] = "\n".join(slines)

    gmap = extract_gatherer_map(html)
    if gmap and str(item_id) in gmap:
        entry = gmap[str(item_id)]
        je = entry.get("jsonequip") or {}
        if result.get("sell_price") is None and je.get("sellprice") is not None:
            try:
                result["sell_price"] = format_sell_price(int(je["sellprice"]))
            except (TypeError, ValueError):
                pass
        if result.get("required_level") is None and je.get("reqlevel") is not None:
            try:
                result["required_level"] = int(je["reqlevel"])
            except (TypeError, ValueError):
                pass
        if result.get("armor") is None and je.get("armor") is not None:
            try:
                result["armor"] = int(je["armor"])
            except (TypeError, ValueError):
                pass
        if result.get("durability_text") is None and je.get("dura") is not None:
            try:
                d = int(je["dura"])
                result["durability_text"] = f"Durability {d} / {d}"
            except (TypeError, ValueError):
                pass

    return result
