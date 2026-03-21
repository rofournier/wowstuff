#!/usr/bin/env bash
# One-shot deploy: stop old container → scrape Wowhead → backup DB → migrate → import JSON → rebuild Docker (no cache) → up.
# Run from project root. Install deps once: pip install -r requirements.txt -r requirements-api.txt
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export DATABASE_URL="${DATABASE_URL:-sqlite:///data/bis.sqlite3}"
export BIS_DATA_ROOT="${BIS_DATA_ROOT:-data/wowhead/bis}"

if [[ -d "${ROOT}/.venv" ]]; then
  # shellcheck source=/dev/null
  source "${ROOT}/.venv/bin/activate"
fi

mkdir -p "${ROOT}/data"

echo "==> Stop previous stack (avoid stale container)"
docker compose down --remove-orphans 2>/dev/null || true

echo "==> Scrape Wowhead BIS → ${BIS_DATA_ROOT}"
python -m scrapers.wowhead.bis.scrape_wowhead_bis --all-classes --out-dir "${BIS_DATA_ROOT}" || {
  echo "Scrape failed — aborting (fix network / Wowhead or run with existing JSON)." >&2
  exit 1
}

echo "==> Backup SQLite (cache last good DB)"
if [[ -f "${ROOT}/data/bis.sqlite3" ]]; then
  cp -a "${ROOT}/data/bis.sqlite3" "${ROOT}/data/bis.sqlite3.bak.$(date -u +%Y%m%dT%H%M%SZ)"
fi

echo "==> Alembic migrate"
alembic upgrade head

echo "==> Import JSON → SQLite"
python "${ROOT}/scripts/import_json_to_sqlite.py"

echo "==> Docker: rebuild without cache + start (fresh image, no stale Python/alembic layers)"
docker compose build --no-cache wow-bis-api
docker compose up -d --force-recreate

echo "==> Health check"
sleep 2
curl -sS -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:3001/healthz || true
