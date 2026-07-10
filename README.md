# VisionReach Backend

FastAPI proxy in front of two Hugging Face Spaces (DR and glaucoma classifiers), deployed to Vercel.

## Endpoints

- `POST /predict/dr` — multipart form field `file` (image) → `{ dr: {class, label, confidence}, recommendation }`
- `POST /predict/glaucoma` — multipart form field `file` (image) → `{ glaucoma: {class, label, confidence}, recommendation }`
- `GET /health` — liveness check

## Local development

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in HF_TOKEN, DR_SPACE, GLAUCOMA_SPACE, ALLOWED_ORIGINS
uvicorn main:app --reload --env-file .env --port 8000
```

Test:

```bash
curl -X POST http://localhost:8000/predict/dr -F "file=@sample.jpg"
curl -X POST http://localhost:8000/predict/glaucoma -F "file=@sample.jpg"
```

## Deploying to Vercel

1. `npm i -g vercel && vercel login`
2. From this `backend/` directory: `vercel` (first run creates the project). Set the Vercel project's **Root Directory** to `backend` if deploying from the repo root instead.
3. Set env vars (Project Settings → Environment Variables, or `vercel env add <NAME>`): `HF_TOKEN`, `DR_SPACE`, `GLAUCOMA_SPACE`, `ALLOWED_ORIGINS`.
4. In Project Settings → Functions, enable Fluid Compute and raise **Function Max Duration** to 60s (this is a project-level dashboard setting, not `vercel.json` — the legacy `builds`/`routes` config used here can't be combined with a `functions` block in `vercel.json`, so max duration is set in the dashboard instead). Hobby's default without this is only 10s, too short for a cold Hugging Face Space.
5. `vercel --prod` to deploy, then hit `https://<project>.vercel.app/health` to confirm the deployment and env vars are good.

## Known limitation

CORS (`ALLOWED_ORIGINS`) is the only access control on these endpoints — no API key. CORS is enforced by browsers, so it stops arbitrary web pages from calling this API, but a compiled native mobile app (or a plain `curl`) doesn't send an `Origin` header the same way and isn't restricted by it. Acceptable for this project's current stage; revisit if abuse becomes a problem.
