from supabase import Client, create_client

from config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_STORAGE_BUCKET, SUPABASE_URL

# Storage-only: this module never touches the profiles/predictions tables --
# that's backend/db/crud.py's job over a direct SQLAlchemy connection. This
# client uses the service-role key, which bypasses Storage RLS entirely, so
# it must stay server-side only (never shipped to the mobile app or admin app).
_client: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

_EXTENSION_BY_CONTENT_TYPE = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/tiff": "tiff",
}


def upload_scan_image(user_id: str, prediction_id: str, contents: bytes, content_type: str) -> str:
    ext = _EXTENSION_BY_CONTENT_TYPE.get(content_type, "jpg")
    path = f"{user_id}/{prediction_id}.{ext}"
    _client.storage.from_(SUPABASE_STORAGE_BUCKET).upload(
        path, contents, {"content-type": content_type}
    )
    return path


def download_image(image_path: str) -> bytes:
    return _client.storage.from_(SUPABASE_STORAGE_BUCKET).download(image_path)
