# SCHEMAS = the shape of JSON going IN (request body) and OUT (response).
# Like TypeScript types, but FastAPI also checks them at runtime:
# a wrong body is rejected with a 422 error before your code runs.
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# ---- IN: what the frontend sends ----

class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


# ---- OUT: what the API sends back ----

class UserOut(BaseModel):
    # from_attributes: build this from a database object (user.name, user.email, ...)
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    created_at: datetime
    # no password field here -> it can never be sent to the frontend


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---- For Step 9 (routers/users.py, not built yet) ----

class UserUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
