#!/usr/bin/env bash
# Usage (depuis la racine du repo sur le VPS, ex. ~/wowstuff) :
#   chmod +x scripts/vps_full_setup.sh
#   ./scripts/vps_full_setup.sh
#
# Enchaîne : venv + deps → scrape Wowhead (--all-classes) → image Docker → import SQLite → docker compose up.
# Variables optionnelles :
#   SKIP_SCRAPE=1     — ne fait que build + import + up (JSON déjà présents dans data/wowhead/bis/)
#   SLEEP_S=1.5       — délai entre requêtes scrape (défaut 1.0)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

OUT_DIR="${OUT_DIR:-$ROOT/data/wowhead/bis}"
SLEEP_S="${SLEEP_S:-1.0}"

echo "==> Répertoire projet: $ROOT"

if [[ ! -f docker-compose.yml ]]; then
  echo "Erreur: docker-compose.yml introuvable (lance ce script depuis le clone wowstuff)." >&2
  exit 1
fi

# --- Python : scraper + import hors conteneur (optionnel si SKIP_SCRAPE) ---
if [[ ! -d .venv ]]; then
  echo "==> Création du venv .venv"
  python3 -m venv .venv
fi

echo "==> pip install (scraper + API/import)"
.venv/bin/pip install -q -U pip
.venv/bin/pip install -q -r requirements.txt -r requirements-api.txt

if [[ "${SKIP_SCRAPE:-0}" != "1" ]]; then
  echo "==> Scrape Wowhead (toutes les classes) → $OUT_DIR"
  echo "    (peut prendre plusieurs minutes)"
  .venv/bin/python -m scrapers.wowhead.bis.scrape_wowhead_bis \
    --all-classes \
    --out-dir "$OUT_DIR" \
    --sleep-s "$SLEEP_S"
else
  echo "==> SKIP_SCRAPE=1 — utilisation des JSON déjà présents dans $OUT_DIR"
fi

if [[ ! -f "$OUT_DIR/index.json" ]]; then
  echo "Erreur: $OUT_DIR/index.json manquant. Lance sans SKIP_SCRAPE ou copie les données." >&2
  exit 1
fi

# --- Docker : image API + import dans bis.db + démarrage ---
echo "==> docker compose build"
docker compose build wow-bis-api

echo "==> Import JSON → SQLite (via conteneur)"
docker compose run --rm \
  -e BIS_DATA_ROOT=/app/data/wowhead/bis \
  wow-bis-api python scripts/import_wowhead_bis.py

echo "==> docker compose up -d"
docker compose up -d

echo "==> OK. Tests rapides :"
echo "    curl -sS http://127.0.0.1:3001/healthz"
echo "    curl -sS 'http://127.0.0.1:3001/api/v1/builds' | head -c 300"
