# WoW BIS API & Wowhead scraper

Stack : **FastAPI** + **SQLite** (données Wowhead BIS) + **Docker**.

## Prérequis

- Python 3.12+ (venv recommandé)
- Dépendances : `pip install -r requirements.txt -r requirements-api.txt`
- Docker / Docker Compose (pour le déploiement conteneurisé)

## Données

- Sortie scraper : `data/wowhead/bis/` (`index.json` + JSON par build)
- Base SQLite : `data/bis.sqlite3` (générée par `scripts/import_json_to_sqlite.py`)

Variables d’environnement :

| Variable | Défaut | Rôle |
|----------|--------|------|
| `DATABASE_URL` | `sqlite:///data/bis.sqlite3` | URL SQLAlchemy (hors Docker : chemin relatif au répertoire de lancement) |
| `BIS_DATA_ROOT` | `data/wowhead/bis` | Racine des JSON pour l’import |

## Migrations

```bash
alembic upgrade head
```

## Import JSON → SQLite

```bash
python scripts/import_json_to_sqlite.py
```

## API (locale)

```bash
uvicorn app.main:app --reload --port 3001
```

### Endpoints

Préfixe applicatif : `/api/v1`.

| Méthode | Chemin | Description |
|---------|--------|-------------|
| GET | `/api/v1/builds` | Liste de tous les builds (résumé) |
| GET | `/api/v1/builds/{class_slug}` | Builds d’une classe (ex. `death-knight`, `mage`) |
| GET | `/api/v1/builds/{class_slug}/{spec_slug}` | Si un seul rôle pour cette spé : détail complet (variants + items). Sinon : liste des rôles sans items (utiliser la route suivante) |
| GET | `/api/v1/builds/{class_slug}/{spec_slug}/{role}` | Détail complet (`dps`, `tank`, `healer`) |
| GET | `/docs` | Swagger UI (URL OpenAPI publique derrière Nginx : voir ci-dessous) |
| GET | `/healthz` | Santé |

Les slugs utilisent des **tirets** (`death-knight`). Le rôle dans l’URL est `healer` (comme dans les données Wowhead) ; `heal` est accepté en alias et normalisé vers `healer`.

## Déploiement une commande (VPS / local)

```bash
./scripts/deploy.sh
```

Enchaîne : `docker compose down` → scrape `--all-classes` → sauvegarde `bis.sqlite3` → `alembic upgrade head` → import → `docker compose build --no-cache` → `up --force-recreate`.

Pour **ne pas** re-scraper : lance manuellement migrations + import puis `docker compose up -d --build`.

### Docker

```bash
docker compose up -d --build
```

Le volume `./data:/app/data` monte la SQLite et les JSON. L’entrée conteneur exécute `alembic upgrade head` puis **uvicorn**.

## Nginx (préfixe public `/bis-api/`)

Conserver un bloc du type :

```nginx
location /bis-api/ {
    proxy_pass http://127.0.0.1:3001/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-Prefix /bis-api;
}
```

**Important** : slash final sur `proxy_pass` pour que `/bis-api/` soit retiré avant l’upstream.

### URLs publiques (exemple `https://votre-domaine`)

Remplacez le host par le vôtre.

| Ressource | URL |
|-----------|-----|
| Liste des builds | `https://<host>/bis-api/api/v1/builds` |
| Builds d’une classe | `https://<host>/bis-api/api/v1/builds/mage` |
| Spé (1 rôle ou liste) | `https://<host>/bis-api/api/v1/builds/priest/holy` |
| Détail par rôle | `https://<host>/bis-api/api/v1/builds/death-knight/frost/dps` |
| Swagger | `https://<host>/bis-api/docs` |
| OpenAPI JSON | `https://<host>/bis-api/openapi.json` |
| Health | `https://<host>/bis-api/healthz` |

## Scraper Wowhead (hors Docker)

```bash
python -m scrapers.wowhead.bis.scrape_wowhead_bis --all-classes --out-dir data/wowhead/bis
```

Voir aussi `scrapers/wowhead/bis/README.md`.
