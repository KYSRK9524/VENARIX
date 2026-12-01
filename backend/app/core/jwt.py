from datetime import datetime,timedelta,timezone
from uuid import UUID

import jwt
from jwt.exceptions import InvalidTokenError

from app.core.config import settings

def create_access_token(subject:str|UUID)->str:
    """
    Create a signed JWT access token.

    Args:
        subject: Unique user identifier (UUID or string).

    Returns:
        Encoded JWT access token.
    """

    now = datetime.now(timezone.utc)

    expire =now + timedelta(
        minutes =settings.access_token_expire_minutes
    )

    payload ={
        "sub":str(subject),
        "iat":now,
        "exp":expire,
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    return token

def verify_access_token(token:str)->str:
    """
    Verify JWT signature and expiration.

    Args:
        token: JWT access token.

    Returns:
        User identifier stored in the token subject.

    Raises:
        InvalidTokenError: If token is invalid or expired.
    """
    payload=jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require":["sub","iat","exp"],},

    )
    subject = payload.get("sub")
    if not subject:
        raise InvalidTokenError("Token subject is missing.")

    return subject


    