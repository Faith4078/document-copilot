# Neon setup

Neon stores all durable Document Copilot data and provides branchable authentication.

1. Create a Neon project and copy both connection strings from **Connection Details**.
2. Set `DATABASE_URL_POOLED` to the URL whose hostname contains `-pooler`, and set `DATABASE_URL_UNPOOLED` to the direct URL. Retain `sslmode=require` on both.
3. Enable **Auth** for the branch in the Neon Console and allow `http://localhost:5173` as a trusted origin.
4. Copy the Auth URL into `frontend/.env` as `VITE_NEON_AUTH_URL`.
5. Set `NEON_AUTH_ISSUER` to the Auth URL's origin only (for example, `https://ep-example.neonauth.region.aws.neon.tech`, without `/neondb/auth`). Set `NEON_AUTH_JWKS_URL` to the complete JWKS URL shown by Neon, including `/neondb/auth/.well-known/jwks.json`. Neon Auth uses the issuer as the JWT audience by default.
6. Keep `GEMINI_EMBEDDING_DIMENSIONS=1536`; the reviewed migration uses that vector width.
7. From `backend/`, run `uv run alembic upgrade head`. Alembic uses `DATABASE_URL_UNPOOLED` and creates `pgvector`, all application tables, the HNSW vector index, and the GIN full-text index. Neon manages its own `neon_auth` schema.
8. Start the API with `uv run uvicorn app.main:app --reload` and check `http://localhost:8000/health`.

Authenticated users receive a Neon Auth JWT. FastAPI verifies it against the branch JWKS before loading or writing their threads. Guests call the public `/chat` endpoint: recent turns are supplied with each request for follow-up context, but no guest messages or citations are inserted into Neon.

If the corpus was embedded with another provider or model, rerun `uv run python -m ingest.manifest ../data/downloads/manifest.json` after migrating. Source documents record their embedding model and width; semantic retrieval excludes legacy vectors until they are re-embedded. Run the pilot query fixture afterward and recalibrate `RETRIEVAL_MAX_COSINE_DISTANCE` against reviewed results before deployment.

Alembic is the schema source of truth. Do not edit application tables manually in the Neon console.
