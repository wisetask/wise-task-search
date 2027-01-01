import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


bearer = HTTPBearer(auto_error=False)
DEFAULT_KEY_PATH = Path(__file__).resolve().parent / "keys" / "jwt-public.pem"


@lru_cache(maxsize=1)
def load_public_key() -> RSAPublicKey:
    path = Path(os.environ.get("JWT_PUBLIC_KEY_PATH", DEFAULT_KEY_PATH))
    try:
        key = serialization.load_pem_public_key(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Unable to load JWT public key from {path}") from exc
    if not isinstance(key, RSAPublicKey):
        raise RuntimeError(f"JWT public key at {path} must be an RSA public key")
    return key


def require_authenticated_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    if credentials is not None:
        try:
            jwt.decode(
                credentials.credentials,
                load_public_key(),
                algorithms=["RS256"],
                issuer=os.environ.get("JWT_ISSUER") or None,
                audience=os.environ.get("JWT_AUDIENCE") or None,
                options={"require": ["exp"]},
            )
            return
        except jwt.InvalidTokenError:
            pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )
