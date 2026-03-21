# WoW BIS Explorer (showcase)

Interface web statique pour présenter l’API **WoW BIS** (`/api/v1/builds/...`). Pensée pour être hébergée sur **Surge**, **Netlify**, **GitHub Pages**, etc.

## Prérequis

- Node 20+
- L’API FastAPI accessible depuis le navigateur (CORS activé sur le serveur ; `CORS_ORIGINS` ou `*` par défaut).

## Développement

```bash
cd web
npm install
cp .env.example .env
# Éditer .env : VITE_API_BASE_URL=http://127.0.0.1:3001
npm run dev
```

## Build pour Surge

```bash
cd web
export VITE_API_BASE_URL=https://votre-domaine-ou-vps/bis-api
npm run build
npx surge dist votre-domaine.surge.sh
```

Ou avec fichier `.env` :

```
VITE_API_BASE_URL=https://vps-3edc37a3.vps.ovh.net/bis-api
```

Puis `npm run build` et déployer le contenu de `dist/`.

## Routes UI

- `/` — liste des builds, filtres **classe** et **rôle**
- `/build/:class/:spec/:role` — détail BIS (variants, slots, items + icônes Wowhead)

## Stack

Vite, React 19, TypeScript, Tailwind, React Router.
