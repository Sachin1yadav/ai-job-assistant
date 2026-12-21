# Account endpoints: /api/v1/users/me. Change name, change password, delete account.
from fastapi import APIRouter, HTTPException, Response

from app.api.deps import CurrentUser, DbSession
from app.core.security import hash_password, verify_password
from app.schemas.user import PasswordChange, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: CurrentUser, db: DbSession):
    user.name = body.name
    db.commit()
    db.refresh(user)
    return user


@router.post("/me/password", status_code=204)
def change_password(body: PasswordChange, user: CurrentUser, db: DbSession):
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    user.hashed_password = hash_password(body.new_password)
    db.commit()
    return Response(status_code=204)


# Deletes the user. ON DELETE CASCADE in the tables removes their profile, jobs, resumes, chats...
@router.delete("/me", status_code=204)
def delete_me(user: CurrentUser, db: DbSession):
    db.delete(user)
    db.commit()
    return Response(status_code=204)
