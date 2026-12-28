from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User
from schemas import (
    UserCreate,
    UserResponse,
    UserLogin,
    TokenResponse,
    ErrorResponse
)
from security import hash_password, verify_password, create_access_token
from dependencies import get_current_user


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    responses={
        500: {
            "model": ErrorResponse,
            "description": "Internal server error"
        }
    }
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register a new user",
    description="Create a user account with a unique email and securely hashed password.",
    responses={
        409: {
            "model": ErrorResponse,
            "description": "User already exists"
        },
        422: {
            "model": ErrorResponse,
            "description": "Validation failed"
        }
    }
)
def register(
    data: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.execute(
        select(User).where(User.email == data.email)
    ).scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="User already exists"
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password)
    )

    try:
        db.add(user)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="User already exists"
        )

    db.refresh(user)

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=200,
    summary="Authenticate user",
    description="Verify user credentials and return a JWT access token.",
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Invalid email or password"
        },
        422: {
            "model": ErrorResponse,
            "description": "Validation failed"
        }
    }
)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    query = select(User).where(User.email == data.email)
    result = db.execute(query)
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Retrieve the profile of the currently authenticated user.",
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Authentication required or invalid token"
        }
    }
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user