from xml.etree.ElementInclude import include

from fastapi import APIRouter,HTTPException,Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserUpdateBySearch,
    UserDeactivateBySearch,
)
from app.db.models import User

router = APIRouter()

@router.get("/")
def root():
    return {
        "message" : "Enterprise AI Resume Generator API",
        "status" : "running"
    }

@router.get("/health")
def health_check():
    return {
        "status":"healthy",
        "application":"Enterprise AI Resume Genarator",
        "version":"1.0.0"
    }

@router.post("/users/",status_code=201,response_model=UserResponse)
def create_user(user_data:UserCreate,
                db:Session =Depends(get_db),):
    # Check whether the email already exists
    existing_user =db.query(User).filter(User.email==user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="email already registered",

        )
    else:
        new_user =User(
            full_name=user_data.full_name,
            email=user_data.email,

        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user

@router.get("/users/",response_model=list[UserResponse])
def get_users(db:Session =Depends(get_db)):
    all_users =db.query(User).filter(User.status_flag=='A').all()
    return all_users

@router.get("/users/by-name/{full_name}",response_model=UserResponse)
def get_user_by_name(full_name:str,
                     db:Session=Depends(get_db)):
    user_data =db.query(User).filter(User.full_name.ilike(f"%{full_name}%")
                                     ).filter(User.status_flag=='A').first()
    if not user_data:
        raise HTTPException(
            status_code=404,
            detail="User Name not found",
        )
    return user_data

@router.patch("/users/update-by-search",response_model=UserResponse)
def update_user(
    update_data:UserUpdateBySearch,
    db:Session=Depends(get_db),
):
    # Step 1: Find user by email or full name
    if update_data.search_email:
        user_data = db.query(User).filter(User.email == update_data.search_email).filter(User.status_flag=='A').first()
    elif update_data.search_full_name:
        user_data =db.query(User).filter(User.full_name.ilike(f"%{update_data.search_full_name}%")).filter(User.status_flag=='A').order_by(User.created_at.asc()).first()
    else:
        raise HTTPException(
            status_code=422,
            detail="Please provide either active search_email or search_full_name to find the Active user.",
        )
    # Step 2: Check whether the active user exists
    if not user_data:
        raise HTTPException(
        status_code=404,
        detail="Active user not found.",
    )
    # Step 3: Check whether the new email is already registered
    if update_data.email:
        existing_user = db.query(User).filter(User.email == update_data.email).first()
        if existing_user and existing_user.id != user_data.id:
            raise HTTPException(
                status_code=409,
                detail="The new email is already registered to another user.",
            )
    try:
        # Step 4: Extract only the fields provided for updating
        changes =update_data.model_dump(include={"full_name","email"},
                                        exclude_unset=True)
        
        # Step 5: Apply the updates to the user object
        for field,value in changes.items():
            setattr(user_data,field,value)

        # Step 6: Save changes to Neon PostgreSQL
        db.commit()
        db.refresh(user_data)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update user information.",
        )
    return user_data

@router.patch("/users/deactivate-by-search",response_model=UserResponse)
def deactivate_user(
    deactivate_data:UserDeactivateBySearch,
    db:Session=Depends(get_db),
):
    # Step 1: Find the user using email or full name
    if deactivate_data.search_email:
        user_data =db.query(User).filter(User.email == deactivate_data.search_email).filter(User.status_flag=='A').first()
    else:
        matching_users = db.query(User).filter(
            User.full_name.ilike(f"%{deactivate_data.search_full_name}%")
        ).filter(User.status_flag=='A').all()
        # Avoid accidentally deactivating the wrong person
        if len(matching_users)>1:
            raise HTTPException(
                status_code=409,
                detail="Multiple users found .Please use email to identify the user.",
            )
        user_data = matching_users[0] if matching_users else None
    # Step 2: Check whether the user exists
    if not user_data:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    # Step 3: Change status from Active to Deactivated
    try:
        user_data.status_flag="D"
        db.commit()
        db.refresh(user_data)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to deactivate user.",
        )
    # Step 4: Return updated user information
    return user_data