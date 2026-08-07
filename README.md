# Document Copilot

Document Copilot is a research chat application for asking questions across a curated document corpus. It retrieves relevant passages, uses Google Gemini to produce an answer, validates citations, and streams the grounded response to the browser.

The pilot corpus is designed for SEC 10 K filings from Apple, Amazon, Alphabet, Microsoft, and NVIDIA. The ingestion pipeline can be extended to additional filings and document collections.

## Features

* Streamed AI responses with research progress feedback
* Hybrid retrieval using pgvector and PostgreSQL full text search
* Citations linked to the exact source passages used for an answer
* Multi turn conversation context
* Guest chat without account creation
* Persistent private history for authenticated users
* Conversation creation, renaming, reopening, and deletion
* Responsive chat interface with a collapsible sidebar
* Neon Auth email and password authentication
* Accessible inputs, keyboard controls, and status notifications
* Idempotent document ingestion with Gemini embeddings

Guest conversations remain in browser memory and are not written to the database. Authenticated conversations, messages, and citations are stored in Neon Postgres.

## How it works

1. The browser submits a question and recent conversation context.
2. FastAPI creates a Gemini embedding for the question.
3. Neon runs semantic vector search and PostgreSQL full text search.
4. The backend combines both result sets with Reciprocal Rank Fusion.
5. Gemini receives the selected source passages and conversation context.
6. The grounding validator checks that every citation maps to a retrieved passage.
7. The validated answer and citations stream to the browser.
8. Authenticated conversations are saved. Guest conversations are not saved.

The assistant is intentionally limited to the indexed corpus. It does not use general web knowledge or provide investment recommendations.

## Technology

* Frontend: Vite, React, TypeScript, Tailwind CSS, and shadcn components
* Backend: Python, FastAPI, PydanticAI, and SQLAlchemy
* Database: Neon Postgres, pgvector, and PostgreSQL full text search
* Authentication: Neon Auth
* AI: Google Gemini chat and embedding models
* Migrations: Alembic
* Notifications: Sonner

## Repository structure

```text
document-copilot/
  backend/       FastAPI service, database models, retrieval, chat, and ingestion
  data/          SEC downloader and local corpus files
  docs/          Product requirements, architecture, and setup guides
  frontend/      Vite and React application
  AGENTS.md      Repository instructions for coding agents
  README.md      Project documentation
```

## Prerequisites

Install the following tools:

* Python 3.12 or newer
* uv
* Node.js 20 or newer
* pnpm
* A Neon project with Auth enabled
* A Gemini API key from Google AI Studio

## Neon setup

Create a Neon project, enable Auth for the selected branch, and add `http://localhost:5173` to the allowed origins.

Copy both database connection strings from Neon:

* Use the pooled connection string for `DATABASE_URL_POOLED`.
* Use the direct connection string for `DATABASE_URL_UNPOOLED`.
* Keep `sslmode=require` on both URLs.

The FastAPI service uses the pooled URL during normal application traffic. Alembic uses the direct URL for migrations.

Neon Auth uses two different URL shapes in this project:

* `VITE_NEON_AUTH_URL` is the complete Auth URL, including `/neondb/auth` when Neon provides that path.
* `NEON_AUTH_JWKS_URL` is the complete JWKS URL, including `/neondb/auth/.well-known/jwks.json`.
* `NEON_AUTH_ISSUER` is only the URL origin. Do not include `/neondb/auth`.

Example:

```text
VITE_NEON_AUTH_URL=https://ep-example.neonauth.region.aws.neon.tech/neondb/auth
NEON_AUTH_JWKS_URL=https://ep-example.neonauth.region.aws.neon.tech/neondb/auth/.well-known/jwks.json
NEON_AUTH_ISSUER=https://ep-example.neonauth.region.aws.neon.tech
```

## Backend configuration

From the repository root:

```powershell
Set-Location backend
Copy-Item .env.example .env
```

Complete `backend/.env`:

```dotenv
DATABASE_URL_POOLED=postgresql://user:password@ep-example-pooler.region.aws.neon.tech/neondb?sslmode=require
DATABASE_URL_UNPOOLED=postgresql://user:password@ep-example.region.aws.neon.tech/neondb?sslmode=require
NEON_AUTH_JWKS_URL=https://ep-example.neonauth.region.aws.neon.tech/neondb/auth/.well-known/jwks.json
NEON_AUTH_ISSUER=https://ep-example.neonauth.region.aws.neon.tech
GEMINI_API_KEY=your-gemini-api-key
GEMINI_CHAT_MODEL=gemini-3.6-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_EMBEDDING_DIMENSIONS=1536
RETRIEVAL_MAX_COSINE_DISTANCE=0.55
GUEST_REQUESTS_PER_MINUTE=10
ALLOWED_ORIGINS=http://localhost:5173
```

Install dependencies and apply migrations:

```powershell
uv sync
uv run alembic upgrade head
```

Start FastAPI:

```powershell
uv run python app/main.py
```

The API is available at `http://localhost:8000`. Check `http://localhost:8000/health` to confirm that it is running.

## Frontend configuration

Open another terminal from the repository root:

```powershell
Set-Location frontend
Copy-Item .env.example .env
```

Complete `frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
VITE_NEON_AUTH_URL=https://ep-example.neonauth.region.aws.neon.tech/neondb/auth
```

Install dependencies and start Vite:

```powershell
pnpm install
pnpm dev
```

Open `http://localhost:5173`.

## Load the document corpus

The application needs indexed documents before it can answer corpus questions.

Edit the settings near the top of `data/download.py`, especially the SEC user agent. From the repository root, download the pilot filings:

```powershell
uv run data/download.py
```

The downloader writes filing files and `manifest.json` under `data/downloads`. Downloaded payloads are ignored by Git.

Ingest the manifest:

```powershell
Set-Location backend
uv run python -m ingest.manifest ../data/downloads/manifest.json
```

Ingestion normalizes each filing, creates chunks, generates Gemini embeddings, and writes the source documents and chunks to Neon. Reprocessing the same filing is idempotent.

If the embedding model changes while retaining 1536 dimensions, run ingestion again so stored vectors match the active model. Changing the vector dimensions also requires an Alembic migration for the vector column and HNSW index before reingestion.

## Authentication behavior

Anyone can chat as a guest. The frontend sends up to twenty recent guest messages with each request so Gemini can answer follow up questions. Guest history disappears when the page is reloaded.

Authenticated users receive a Neon Auth JWT. FastAPI verifies its signature, issuer, audience, expiration, subject, and email against the branch JWKS. Authenticated users can access only their own conversation threads.

Passwords must contain at least eight characters.

## API routes

* `GET /health`: public service health check
* `GET /me`: verify the authenticated user and create their profile
* `POST /chat`: stream a guest answer
* `GET /threads`: list the authenticated user's conversations
* `POST /threads`: create a conversation
* `PATCH /threads/{thread_id}`: rename a conversation
* `DELETE /threads/{thread_id}`: delete a conversation and its messages
* `GET /threads/{thread_id}/messages`: load authenticated conversation history
* `POST /threads/{thread_id}/chat`: stream and save an authenticated answer

Chat responses use newline delimited JSON events for status updates, text fragments, citations, errors, and completion.

## Database schema

Alembic manages the application schema. The main tables are:

* `profiles`
* `chat_threads`
* `chat_messages`
* `message_citations`
* `source_documents`
* `document_chunks`

The migrations also enable pgvector and create vector, full text, HNSW, and GIN indexes required by retrieval.

Do not edit application tables manually in the Neon Console. Create and apply Alembic migrations for schema changes.

## Quality checks

Run backend checks from `backend`:

```powershell
uv run pytest -m "not integration"
uv run ruff check .
```

Run frontend checks from `frontend`:

```powershell
pnpm typecheck
pnpm lint
pnpm build
```

The production build performs TypeScript compilation before creating the Vite bundle.

Integration tests require live Neon and Gemini credentials. The normal backend test suite does not contact external services.

## Troubleshooting

### Authentication returns 401

Confirm that `NEON_AUTH_ISSUER` contains only the origin of the Neon Auth URL. Restart FastAPI after changing any environment variable because backend settings load at startup.

Confirm that the complete frontend Auth URL and JWKS URL belong to the same Neon branch as the database URLs.

### The backend cannot be reached

Check `http://localhost:8000/health`, confirm `VITE_API_BASE_URL`, and make sure `ALLOWED_ORIGINS` includes the exact frontend origin.

### The assistant cannot answer document questions

Confirm that migrations completed and that the corpus was ingested. A healthy chat service cannot answer from an empty document corpus.

### Migrations fail

Run Alembic from the `backend` directory and confirm that `DATABASE_URL_UNPOOLED` is the direct Neon connection string.

### Gemini requests fail

Confirm the API key, model names, embedding dimensions, and project quota. Restart FastAPI after updating the environment.

## Additional documentation

* [Product requirements](docs/PRD.md)
* [Architecture](docs/architecture.md)
* [Neon setup](docs/guides/neon-setup.md)
* [Backend setup](docs/guides/backend-setup.md)
* [Frontend setup](docs/guides/frontend-setup.md)
* [Client brief](docs/client-brief.md)
