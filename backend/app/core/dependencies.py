
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jwt.exceptions import InvalidTokenError

from app.core.jwt import verify_access_token
from app.db.session import get_db
from app.db.models import User


# Extract Bearer token from incoming API requests
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Authenticate the user using the JWT access token.

    1. Extract the JWT token.
    2. Verify its signature and expiration.
    3. Extract the user ID.
    4. Retrieve the user from PostgreSQL.
    5. Confirm the account is active.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Check whether the request contains a Bearer token
    if credentials is None:
        raise credentials_exception

    token = credentials.credentials

    try:
        user_id = verify_access_token(token)
    except InvalidTokenError:
        raise credentials_exception

    # Retrieve the authenticated user from PostgreSQL
    user_data = db.query(User).filter(User.id == user_id).first()

    if user_data is None:
        raise credentials_exception

    # Allow only active accounts
    if user_data.status_flag != "A":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact support.",
        )

    return user_data
