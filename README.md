# wowstuff — Wowhead BIS API

API **FastAPI** + **SQLite** pour servir les builds BIS Wowhead (classes, specs, rôles, variants, items par slot).

## Prérequis

- Python 3.12+
- Dépendances : `pip install -r requirements-api.txt`

## Base de données

- Variable **`DATABASE_URL`** (défaut : `sqlite:///./data/bis.db`).
- Schéma : **Alembic** (`alembic/upgrade head`).

```bash
alembic upgrade head
```

## Import depuis les JSON (scraper)

Les fichiers sous `data/wowhead/bis/` (`index.json` + un JSON par build) peuvent être importés une fois la migration appliquée :

```bash
export DATABASE_URL=sqlite:///./data/bis.db
export BIS_DATA_ROOT=data/wowhead/bis   # optionnel, défaut ci-dessus
python scripts/import_wowhead_bis.py
```

Réimport : idempotent (remplace variants/items pour chaque build).

## Lancer l’API

```bash
export DATABASE_URL=sqlite:///./data/bis.db
uvicorn app.main:app --reload --port 3001
```

- Santé : `GET /healthz`
- OpenAPI : `GET /openapi.json` (derrière Nginx, préfixer avec `/bis-api` si configuré)

### Routes principales (`/api/v1`)

| Méthode | Chemin |
|--------|--------|
| GET | `/builds` — index global |
| GET | `/builds/{class}` — builds pour une classe (`death-knight`, …) |
| GET | `/builds/{class}/{spec}` — index des rôles pour ce spec |
| GET | `/builds/{class}/{spec}/{role}` — payload complet (équivalent ancien JSON) |
| GET | `.../{role}/variants` |
| GET | `.../{role}/variants/{variant_id}/slots` |
| GET | `.../{role}/variants/{variant_id}/slots/{slot_name}` |
| GET | `.../{role}/variants/{variant_id}/items/{item_id}` |

Les slugs d’URL acceptent **kebab-case** ou **snake_case** (`death_knight` → `death-knight`).

## Docker

Voir [`docker-compose.yml`](docker-compose.yml) : volume `./data` monté sur `/app/data` pour persister `bis.db`. Au démarrage du conteneur, **`alembic upgrade head`** est déjà exécuté (voir [`Dockerfile`](Dockerfile)).

### Tout lancer sur le VPS (scrape + base + API)

Prérequis système (Ubuntu/Debian) :

```bash
sudo apt update && sudo apt install -y python3-venv python3-pip
# si `python3 -m venv` échoue encore : sudo apt install -y python3.13-venv
```

Depuis la racine du dépôt cloné sur le serveur :

```bash
chmod +x scripts/vps_full_setup.sh
./scripts/vps_full_setup.sh
```

- Crée `.venv`, installe `requirements.txt` + `requirements-api.txt`
- Scrape **toutes** les classes Wowhead vers `data/wowhead/bis/`
- Rebuild l’image, importe dans `data/bis.db`, `docker compose up -d`

Réimport sans rescraper (JSON déjà là) :

```bash
SKIP_SCRAPE=1 ./scripts/vps_full_setup.sh
```

Sans paquet `python3-venv` (pip utilisateur uniquement) :

```bash
rm -rf .venv   # si une création de venv a échoué avant
USE_SYSTEM_PYTHON=1 ./scripts/vps_full_setup.sh
```

Si le scrape échoue avec **`Permission denied`** sur `data/wowhead/bis/...` : le volume `./data` a souvent été rempli par Docker en **root**. Corriger une fois :

```bash
sudo chown -R "$USER:$USER" data
```

### Import manuel seulement

Le script d’import lance **`alembic upgrade head`** avant d’importer (nécessaire avec `docker compose run`, qui n’exécute pas le `CMD` du Dockerfile). Tu peux **relancer uniquement l’import** après une erreur, sans rescraper :

```bash
docker compose run --rm -e BIS_DATA_ROOT=/app/data/wowhead/bis wow-bis-api python scripts/import_wowhead_bis.py
docker compose up -d
```

Pour sauter les migrations (déjà appliquées) : `--skip-migrations`.
