# Règles pour les agents — Langgraph-RAG

RAG pédagogique : import de documents (Docling), découpage, vecteurs (Chroma), questions/réponses (LangGraph + OpenAI). Le README détaille installation et déploiement.

## Architecture
- `api/` : FastAPI, Python 3.12.
  - `app/routes/` : `rag.py` (ingestion, documents, requêtes), `settings.py`, `health.py`.
  - `app/services/` : `docling_ingest.py`, `vector_store.py`, `rag_graph.py` (retrieve puis generate), `settings_service.py`.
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
- L'API n'a pas encore d'authentification : toute nouvelle route d'écriture ou appel payant (OpenAI) doit être protégée par une clé côté serveur, jamais par une variable `NEXT_PUBLIC_`.
- Plafonner la taille des uploads avant de lire le fichier.
- Jamais de secret dans le dépôt (`OPENAI_API_KEY` dans les variables Render).
