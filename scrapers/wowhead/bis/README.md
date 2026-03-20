# Wowhead BIS Scraper (Work in progress)

Objectif: extraire le tableau **Best-in-Slot Gear** Wowhead pour chaque build (classe/spec/role) et générer des JSON de comparaison.

## Installation

```bash
python -m pip install -r requirements.txt
```

## Run (Death Knight)

```bash
python -m scrapers.wowhead.bis.scrape_wowhead_bis --class-slug death-knight --out-dir data/wowhead/bis
```

## Run (toutes les classes featured)

```bash
python -m scrapers.wowhead.bis.scrape_wowhead_bis --all-classes --out-dir data/wowhead/bis --sleep-s 0.5
```

## Sortie

- `data/wowhead/bis/index.json` (global)
- `data/wowhead/bis/<class_slug>/index.json` (index de la classe)
- `data/wowhead/bis/<class_slug>/<spec_slug>_<role>.json` (un JSON par build)

> Le parsing BIS récupère les items par slot et reconstruit `item_id`/`item_url` quand nécessaire (cas Wowhead “bracket shortcodes”).

