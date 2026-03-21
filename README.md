# WoW BIS API & Wowhead scraper

Stack : **FastAPI** + **SQLite** (données Wowhead BIS) + **Docker**.

## Prérequis

- Python 3.12+ (venv recommandé)
- Dépendances : `pip install -r requirements.txt -r requirements-api.txt`
- Docker / Docker Compose (pour le déploiement conteneurisé)

## Données

- Sortie scraper : `data/wowhead/bis/` (`index.json` + JSON par build)
- Base SQLite : `data/bis.sqlite3` (générée par `scripts/import_json_to_sqlite.py`)

### Scraper Wowhead (détails par item)

Par défaut, après chaque page BIS, le scraper récupère **une page par `item_id` unique** (`https://www.wowhead.com/item=<id>`) pour enrichir les entrées avec les « Quick Facts » (stats, niveau d’objet, prix de vente, etc.). Les réponses sont mises en cache sur disque dans `data/wowhead/item_cache/<item_id>.json` pour ne pas re-télécharger les mêmes items entre runs.

| Option | Rôle |
|--------|------|
| `--skip-item-details` | Désactive les requêtes `/item=…` (scraping plus rapide, pas de stats dans le JSON). |
| `--item-cache-dir` | Répertoire du cache (défaut : `data/wowhead/item_cache`). |
| `--item-detail-sleep-s` | Pause entre deux requêtes item (défaut : `0.75` s). |

Exemple : `python -m scrapers.wowhead.bis.scrape_wowhead_bis --class-slug mage --skip-item-details`

Variables d’environnement :

| Variable | Défaut | Rôle |
|----------|--------|------|
| `DATABASE_URL` | `sqlite:///data/bis.sqlite3` | URL SQLAlchemy (hors Docker : chemin relatif au répertoire de lancement) |
| `BIS_DATA_ROOT` | `data/wowhead/bis` | Racine des JSON pour l’import |
| `CORS_ORIGINS` | `*` | Origines autorisées pour le front (ex. `https://xxx.surge.sh` ou liste séparée par des virgules) |

## Interface web (showcase)

Projet **Vite + React** dans [`web/`](web/) : liste des builds (filtres classe / rôle), fiche détail avec variants, slots et icônes d’items. Conçu pour **Surge** / hébergement statique.

```bash
cd web && npm install && cp .env.example .env
# VITE_API_BASE_URL=https://votre-vps/bis-api
npm run build
# déployer le dossier web/dist/ (ex. surge dist)
```

Voir [`web/README.md`](web/README.md).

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

    # Optionnel mais utile si le conteneur est ancien ou si les en-têtes CORS ne remontent pas :
    # navigateurs (Surge, etc.) ont besoin de Access-Control-Allow-Origin.
    add_header Access-Control-Allow-Origin * always;
    add_header Access-Control-Allow-Methods "GET, HEAD, OPTIONS" always;
    add_header Access-Control-Allow-Headers "*" always;
}
```

**Important** : slash final sur `proxy_pass` pour que `/bis-api/` soit retiré avant l’upstream.

**CORS** : l’API FastAPI envoie aussi les en-têtes CORS (`CORSMiddleware`, `CORS_ORIGINS` ou `*` par défaut). Après modification du code, **rebuild** l’image Docker sur le VPS. Si l’erreur persiste, garde les trois `add_header … always` ci-dessus (sans casser le `proxy_pass`).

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
