import jwt
from fastapi import Header, HTTPException

from config import SUPABASE_URL

# This project's Supabase JWTs are signed with the newer asymmetric ES256
# signing keys (confirmed via <SUPABASE_URL>/auth/v1/.well-known/jwks.json),
# not the legacy shared HS256 secret -- so verification goes through the
# public JWKS endpoint instead of a shared secret. PyJWKClient fetches and
# caches the signing key matching the token's `kid` header automatically,
# including across key rotation.
_JWKS_URL = f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json"
_jwk_client = jwt.PyJWKClient(_JWKS_URL)


async def require_user(authorization: str | None = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or malformed Authorization header")

    token = authorization.removeprefix("Bearer ")
    try:
        signing_key = _jwk_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(token, signing_key.key, algorithms=["ES256"], audience="authenticated")
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token missing subject claim")

    return user_id
