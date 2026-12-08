# DocMind AI

**Ask questions about your documents and get answers grounded only in their content, with sources.**

Upload a PDF, DOCX or TXT file. DocMind splits it into chunks, embeds them with Gemini, stores the vectors in PostgreSQL + pgvector, and answers questions using retrieval-augmented generation (RAG).

**Live demo:** https://YOUR-APP.vercel.app · **API docs:** https://docmind-ai-api-pnzc.onrender.com/docs

> The backend runs on a free tier that sleeps when idle, so the first request can take up to a minute.

## How it works

```
Upload ──► extract text ──► split into 1,000-char chunks (200 overlap)
                                   │
                                   ▼
                      Gemini embeddings (768-dim)
                                   │
                                   ▼
                  PostgreSQL + pgvector (HNSW cosine index)
                                   ▲
Question ──► query embedding ──────┘ top-k nearest chunks
                                   │
                                   ▼
            Gemini answers using only those chunks, citing each one
```

## Tech stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, Pydantic, Uvicorn |
| Database | PostgreSQL 17 + pgvector, HNSW index, SQLAlchemy 2, Alembic migrations |
| AI | Google Gemini: `gemini-embedding-001` (embeddings), Gemini Flash (answers) |
| Parsing | pypdf, python-docx |
| Frontend | React + Vite |
| Hosting | Render (API), Neon (Postgres), Vercel (frontend) |

## Features

- Upload PDF, DOCX and TXT files; text is extracted, chunked and embedded in one transaction
- Semantic search: find passages by meaning, with similarity scores
- Ask questions: answers cite the exact document and chunk they came from
- The model is told to say when the answer isn't in the documents instead of guessing
- Upload limits (5 MB, 100 chunks) protect the public demo's API quota

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Service health |
| GET | `/db-health` | Database connectivity |
| GET | `/documents/` | List indexed documents |
| POST | `/documents/upload` | Upload and index a document |
| POST | `/search/` | Semantic search over chunks |
| POST | `/ask/` | Ask a question answered from your documents |

## Run locally

1. Start the database: `docker compose up -d`
2. Backend (from `backend/`):

   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env      # then add your GEMINI_API_KEY
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

3. Frontend (from `frontend/`):

   ```
   npm install
   npm run dev
   ```

   Open http://localhost:5173. Set `VITE_API_URL` in `frontend/.env` if the API is not on `http://127.0.0.1:8000`.

## Deploy

- **Database:** create a Neon project (pgvector is built in) and run `alembic upgrade head` against it.
- **Backend:** in Render choose *New → Blueprint* and pick this repo; `render.yaml` configures it. Set `GEMINI_API_KEY`, `DATABASE_URL` (use the `postgresql+psycopg://` prefix) and `CORS_ORIGINS` (the frontend URL).
- **Frontend:** import the repo into Vercel with root directory `frontend`, and set `VITE_API_URL` to the Render URL.
