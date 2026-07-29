import os

HF_TOKEN = os.environ.get("HF_TOKEN")
DR_SPACE = os.environ.get("DR_SPACE")
GLAUCOMA_SPACE = os.environ.get("GLAUCOMA_SPACE")

_raw_origins = os.environ.get("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# Pooled Postgres connection string (Supabase pooler, port 6543, transaction
# mode) for the backend_service role -- see backend/db/engine.py.
DATABASE_URL = os.environ.get("DATABASE_URL")

# Storage only -- the DB layer uses DATABASE_URL/SQLAlchemy, not these.
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "scan-images")

_missing = [
    name
    for name, value in [
        ("HF_TOKEN", HF_TOKEN),
        ("DR_SPACE", DR_SPACE),
        ("GLAUCOMA_SPACE", GLAUCOMA_SPACE),
        ("DATABASE_URL", DATABASE_URL),
        ("SUPABASE_URL", SUPABASE_URL),
        ("SUPABASE_SERVICE_ROLE_KEY", SUPABASE_SERVICE_ROLE_KEY),
    ]
    if not value
]
if _missing:
    raise RuntimeError(f"Missing required environment variable(s): {', '.join(_missing)}")
