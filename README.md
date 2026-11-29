# VisionReach Backend

The FastAPI backend serves VisionReach's diabetic retinopathy and glaucoma screening workflows. It verifies Supabase access tokens, calls the classifiers through Gradio on Hugging Face Spaces, generates PDF reports, and stores scan results and images in Supabase.

| Project | What it provides |
| --- | --- |
| [Live VisionReach app](https://vision-reach-web.vercel.app/) | The deployed screening interface. |
| [Web and mobile app](https://github.com/hewan2003/vision-reach-web) | The Expo client that calls this API. |
| [Admin dashboard](https://github.com/hewan2003/vision-reach-admin) | The Next.js interface for reviewing saved scans and reports. |

## Configure Supabase and the model services

1. Create a development Supabase project with ES256 signing keys.
2. Apply the SQL files in [`migrations/`](migrations) in order. Replace the `backend_service` password placeholder when applying the initial migration.
3. Create a private Storage bucket named `scan-images`.
4. Copy [`.env.example`](.env.example) to `.env`. Set `DATABASE_URL` for the `backend_service` role using the transaction pooler, and fill in the Supabase URL, server-side Storage key, and allowed client origins.
5. Set `DR_SPACE` and `GLAUCOMA_SPACE` to your Gradio Spaces and provide a server-side `HF_TOKEN` with access. Each Space must expose a `/predict` endpoint that accepts an image and returns a label with confidence scores.

Keep the database credentials, Storage key, and Hugging Face token in the backend environment.

## Run the API locally

Use Python 3.10 or newer. Create and activate a virtual environment before installing dependencies.

```sh
python -m venv .venv
python -m pip install -r requirements.txt
python -m uvicorn main:app --env-file .env --reload --port 8000
```

The [interactive API reference](http://localhost:8000/docs) lists request and response schemas.

| Route | Purpose |
| --- | --- |
| `GET /health` | Check API availability. |
| `POST /predict/dr` | Submit a retinal image for diabetic retinopathy prediction. |
| `POST /predict/glaucoma` | Submit a retinal image for glaucoma prediction. |
| `GET /predictions/{prediction_id}/report` | Regenerate the PDF for an accessible scan. |
| `POST /predictions/{prediction_id}/feedback` | Submit an optional reference label for a saved scan. |

All routes except the health check require a Supabase access token. Prediction uploads use a multipart field named `file`. Use test images for development.
