# Règles pour les agents — Langgraph-RAG

RAG pédagogique : import de documents (Docling), découpage, vecteurs (Chroma), questions/réponses (LangGraph + OpenAI). Le README détaille installation et déploiement.

## Architecture
- `api/` : FastAPI, Python 3.12.
  - `app/routes/` : `rag.py` (ingestion, documents, requêtes), `settings.py`, `health.py`.
  - `app/services/` : `docling_ingest.py`, `vector_store.py`, `rag_graph.py` (retrieve puis generate), `settings_service.py`.
  - `app/security.py` : clé d'administration, limite de débit, taille d'upload.
  - `app/middleware/frontend_guard.py` : contrôle Origin/Referer et clé optionnelle. Ce n'est pas une authentification (en-têtes falsifiables, clé visible dans le front).
  - Imports lourds (docling, chroma, torch) faits à la demande pour que Render ouvre le port vite.
- `frontend/` : Next.js (Pages Router, export statique) publié sur GitHub Pages.

## Commandes
- API : `cd api && pip install -r requirements.txt && uvicorn app.main:app --reload`.
- Tests API : `cd api && pytest -q` (dépendances légères suffisent).
- Front : `cd frontend && npm ci && npm run build`.

## Déploiement
- Front publié par `deploy-frontend.yml` seulement si les tests de l'API passent.
- API sur Render (`api/render.yaml`), redéployée après checks verts. Le disque Chroma demande une offre payante.

## Règles
- `app/security.py` protège l'API : `require_admin` (en-tête `X-Admin-Key` = `ADMIN_API_KEY`) sur toute route qui écrit ou change les réglages, `limit_queries` sur les appels OpenAI, `read_upload_limited` pour lire un fichier importé. Toute nouvelle route d'écriture ou appel payant les utilise ; jamais de clé dans une variable `NEXT_PUBLIC_`.
- Le front garde la clé d'administration saisie dans `sessionStorage` (`components/AdminKeyField.tsx`).
- Jamais de secret dans le dépôt (`OPENAI_API_KEY` dans les variables Render).
