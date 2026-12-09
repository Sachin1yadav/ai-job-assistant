from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Profile, User
from app.schemas.user import LoginIn, RegisterIn, TokenOut, UserOut
from app.services.profile_service import empty_profile_data

router = APIRouter(prefix="/auth", tags=["auth"])


# POST /api/v1/auth/register  body: RegisterIn  ->  returns UserOut
@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: DbSession):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(name=body.name, email=email, hashed_password=hash_password(body.password))
    db.add(user)
    db.flush()  # sends the INSERT so user.id exists, but doesn't commit yet

    # Every new user starts with an empty profile.
    db.add(Profile(user_id=user.id, data=empty_profile_data(user)))
    db.commit()  
    return user


# POST /api/v1/auth/login  body: LoginIn  ->  returns token + user
@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: DbSession):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenOut(access_token=create_access_token(user.id), user=user)


# GET /api/v1/auth/me
@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
