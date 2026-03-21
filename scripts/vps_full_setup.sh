#!/usr/bin/env bash
# Usage (depuis la racine du repo sur le VPS, ex. ~/wowstuff) :
#   chmod +x scripts/vps_full_setup.sh
#   ./scripts/vps_full_setup.sh
#
# Prérequis Ubuntu/Debian (venv) :
#   sudo apt update && sudo apt install -y python3-venv python3-pip
#   # si besoin version explicite : python3.13-venv
#
# Enchaîne : venv + deps → scrape Wowhead (--all-classes) → image Docker → import SQLite → docker compose up.
# Variables optionnelles :
#   SKIP_SCRAPE=1          — ne fait que build + import + up (JSON déjà présents dans data/wowhead/bis/)
#   SLEEP_S=1.5            — délai entre requêtes scrape (défaut 1.0)
#   USE_SYSTEM_PYTHON=1    — pas de venv : pip install --user (si python3-venv indisponible)
#
# Si "Permission denied" sur data/ : Docker a souvent créé ./data en root. Corriger :
#   sudo chown -R "$USER:$USER" data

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

# --- Python : scraper (hors conteneur) ---
PY=""
if [[ "${USE_SYSTEM_PYTHON:-0}" == "1" ]]; then
  echo "==> Mode USE_SYSTEM_PYTHON=1 (pip install --user)"
  if ! python3 -m pip install -q -U pip 2>/dev/null; then
    echo "Installez pip : sudo apt install -y python3-pip" >&2
    exit 1
  fi
  python3 -m pip install -q --user -r requirements.txt -r requirements-api.txt
  PY="python3"
else
  # Supprime un venv incomplet (échec précédent sans ensurepip)
  if [[ -d .venv ]] && [[ ! -x .venv/bin/python ]]; then
    echo "==> Suppression .venv invalide"
    rm -rf .venv
  fi

  if [[ ! -d .venv ]]; then
    echo "==> Création du venv .venv"
    if ! python3 -m venv .venv; then
      echo "" >&2
      echo "Échec: paquet venv manquant sur Debian/Ubuntu. Installez-le puis relancez :" >&2
      echo "  sudo apt update && sudo apt install -y python3-venv" >&2
      echo "  # ou : sudo apt install -y python3.13-venv" >&2
      echo "" >&2
      echo "Sans droits admin, essayez :" >&2
      echo "  USE_SYSTEM_PYTHON=1 ./scripts/vps_full_setup.sh" >&2
      exit 1
    fi
  fi

  echo "==> pip install (scraper + API/import)"
  .venv/bin/pip install -q -U pip
  .venv/bin/pip install -q -r requirements.txt -r requirements-api.txt
  PY=".venv/bin/python"
fi

ensure_data_writable() {
  mkdir -p "$OUT_DIR"
  local testfile="$OUT_DIR/.write_test_$$"
  if ! touch "$testfile" 2>/dev/null; then
    _fail_data_perms
  fi
  rm -f "$testfile"
  # Sous-dossiers créés par Docker (root) : le scrape ne peut pas écrire dedans
  if find "$OUT_DIR" -mindepth 1 -not -writable 2>/dev/null | grep -q .; then
    _fail_data_perms
  fi
}

_fail_data_perms() {
  echo "" >&2
  echo "Impossible d'écrire sous : $OUT_DIR" >&2
  echo "Cause fréquente : le volume Docker ./data contient des fichiers root (conteneur)." >&2
  echo "Corrige les droits puis relance :" >&2
  echo "  sudo chown -R \"\$USER:\$USER\" \"$ROOT/data\"" >&2
  echo "" >&2
  exit 1
}

if [[ "${SKIP_SCRAPE:-0}" != "1" ]]; then
  ensure_data_writable
  echo "==> Scrape Wowhead (toutes les classes) → $OUT_DIR"
  echo "    (peut prendre plusieurs minutes)"
  "$PY" -m scrapers.wowhead.bis.scrape_wowhead_bis \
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

echo "==> Migrations + import JSON → SQLite (via conteneur ; pas besoin de rescraper si ça échoue après le scrape)"
docker compose run --rm \
  -e BIS_DATA_ROOT=/app/data/wowhead/bis \
  wow-bis-api python scripts/import_wowhead_bis.py

echo "==> docker compose up -d"
docker compose up -d

echo "==> OK. Tests rapides :"
echo "    curl -sS http://127.0.0.1:3001/healthz"
echo "    curl -sS 'http://127.0.0.1:3001/api/v1/builds' | head -c 300"
