# VisionReach Backend

FastAPI proxy in front of two Hugging Face Spaces (DR and glaucoma classifiers), deployed to Vercel. Every prediction requires a Supabase Auth JWT, and is persisted (image + result row) to Supabase.

## Endpoints

- `POST /predict/dr` — auth required (`Authorization: Bearer <supabase access token>`), multipart form field `file` (image) → `{ dr: {class, label, confidence}, recommendation, report_base64, prediction_id }`
- `POST /predict/glaucoma` — same shape, for `glaucoma`
- `GET /predictions/{prediction_id}/report` — auth required, regenerates the PDF report for a past scan (own scans, or any scan if the caller is an admin)
- `GET /health` — liveness check

## Supabase setup (one-time)

1. Create a Supabase project. From **Project Settings → API** note the project URL and `service_role` key. From **Project Settings → Database** note the **pooled connection string** (port 6543, transaction mode).
2. In the SQL editor, run `backend/migrations/0001_init.sql`, then `0002_fix_admin_policy_recursion.sql` — these create the `profiles`/`predictions` tables, RLS policies, the `backend_service` Postgres role this backend connects as (fill in a real password for that role before running), and a `SECURITY DEFINER` helper used by the admin RLS policies.
3. In Storage, create a **private** bucket named `scan-images`.
4. Fill in `DATABASE_URL` (using the `backend_service` role's password), `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` below.

Note on JWT verification: `jwt_auth.py` verifies the mobile app's Supabase Auth token via the project's public JWKS endpoint (`<SUPABASE_URL>/auth/v1/.well-known/jwks.json`), using `ES256` — this matches Supabase's current default (asymmetric signing keys) for new projects. No JWT secret env var is needed. If your project instead still uses the legacy shared HS256 secret (older projects), `jwt_auth.py` will need adjusting back to `jwt.decode(token, secret, algorithms=["HS256"], ...)`.

## Local development

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in HF_TOKEN, DR_SPACE, GLAUCOMA_SPACE, ALLOWED_ORIGINS, and the Supabase vars above
uvicorn main:app --reload --env-file .env --port 8000
```

Test (needs a real Supabase access token for a signed-up user — e.g. copy it from the mobile app's session, or sign in via `supabase.auth.signInWithPassword` in a scratch script):

```bash
curl -X POST http://localhost:8000/predict/dr \
  -H "Authorization: Bearer <supabase-access-token>" \
  -F "file=@sample.jpg"
```

## Deploying to Vercel

1. `npm i -g vercel && vercel login`
2. From this `backend/` directory: `vercel` (first run creates the project). Set the Vercel project's **Root Directory** to `backend` if deploying from the repo root instead.
3. Set env vars (Project Settings → Environment Variables, or `vercel env add <NAME>`): `HF_TOKEN`, `DR_SPACE`, `GLAUCOMA_SPACE`, `ALLOWED_ORIGINS`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`.
4. In Project Settings → Functions, enable Fluid Compute and raise **Function Max Duration** to 60s (this is a project-level dashboard setting, not `vercel.json` — the legacy `builds`/`routes` config used here can't be combined with a `functions` block in `vercel.json`, so max duration is set in the dashboard instead). Hobby's default without this is only 10s, too short for a cold Hugging Face Space.
5. `vercel --prod` to deploy, then hit `https://<project>.vercel.app/health` to confirm the deployment and env vars are good.

## Known limitation

CORS (`ALLOWED_ORIGINS`) restricts which web origins can call these endpoints, and every `/predict/*` and `/predictions/*` route now also requires a valid Supabase Auth JWT (`require_user` in `jwt_auth.py`) — but there's no rate limiting yet, and each authenticated call triggers a paid Hugging Face Space inference. Worth adding if abuse becomes a problem.

## Persistence

`storage.py` uploads the original image to the private `scan-images` Supabase Storage bucket, and `db/crud.py` inserts a row into `predictions` (via a direct SQLAlchemy/`asyncpg` connection as the `backend_service` Postgres role, not through the Supabase REST client) — see `backend/migrations/0001_init.sql` for the schema and `db/engine.py` for the connection setup. If persistence fails after a successful inference, the request still succeeds (the user still gets their result) but the attempt is logged as a warning and no row is saved — this is a deliberate availability-over-strict-audit tradeoff.
