
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, EmailStr, Field

from app.db.session import get_db
from app.db.models import User
from app.schemas.user import UserRegister, UserResponse
from app.core.security import hash_password, verify_password
from app.core.jwt import create_access_token
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# Request models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


# User registration
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    normalized_email = str(user_data.email).strip().lower()

    existing_user: User | None = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    hashed_password = hash_password(user_data.password)

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=normalized_email,
        password_hash=hashed_password,
        status_flag="A",
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    return new_user


# User login
@router.post("/login")
def login_user(
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    normalized_email = str(login_data.email).strip().lower()

    user_data = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if not user_data or not user_data.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not verify_password(
        login_data.password,
        user_data.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if user_data.status_flag != "A":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact support."
        )

    access_token = create_access_token(user_data.id)

    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": 2700,
    }


# Change password for an authenticated user
@router.post("/change-password")
def change_password(
    password_data: ChangePasswordRequest,
    user_data: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Step 1: Verify the current password
    if not user_data.password_hash or not verify_password(
        password_data.current_password,
        user_data.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    # Step 2: Validate the new password
    new_password = password_data.new_password

    password_valid = (
        len(new_password) >= 8
        and any(char.isupper() for char in new_password)
        and any(char.islower() for char in new_password)
        and any(char.isdigit() for char in new_password)
    )

    if not password_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "New password must contain at least 8 characters, "
                "one uppercase letter, one lowercase letter and one number."
            )
        )

    # Step 3: Prevent reusing the current password
    if verify_password(
        new_password,
        user_data.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password."
        )

    # Step 4: Hash the new password using Argon2id
    new_password_hash = hash_password(new_password)

    # Step 5: Update the user's password in Neon PostgreSQL
    try:
        user_data.password_hash = new_password_hash

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update password. Please try again."
        )

    return {
        "message": "Password updated successfully."
    }


# Get authenticated user's profile
@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    user_data: User = Depends(get_current_user),
):
    return user_data
