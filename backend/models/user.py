from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional

class UserBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    username: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$")

class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def password_max_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password tidak boleh melebihi 72 byte.")
        return value

class UserLogin(BaseModel):
    username: str # OAuth2 standard uses username field for email/username
    password: str = Field(min_length=1, max_length=72)

class UserInDB(UserBase):
    hashed_password: str
    disabled: bool = False

class User(UserBase):
    id: str
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
