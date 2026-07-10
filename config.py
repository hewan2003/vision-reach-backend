import os

HF_TOKEN = os.environ.get("HF_TOKEN")
DR_SPACE = os.environ.get("DR_SPACE")
GLAUCOMA_SPACE = os.environ.get("GLAUCOMA_SPACE")

_raw_origins = os.environ.get("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

_missing = [
    name
    for name, value in [("HF_TOKEN", HF_TOKEN), ("DR_SPACE", DR_SPACE), ("GLAUCOMA_SPACE", GLAUCOMA_SPACE)]
    if not value
]
if _missing:
    raise RuntimeError(f"Missing required environment variable(s): {', '.join(_missing)}")
