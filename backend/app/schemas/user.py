from pydantic import(
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    model_validator,
    field_validator,
)

from datetime import datetime
from uuid import UUID


class UserCreate(BaseModel):
    email:EmailStr
    full_name:str = Field(min_length=2,max_length=200)

class UserRegister(BaseModel):
    full_name:str =Field(min_length=2,max_length=200)
    email:EmailStr
    password:str=Field(min_length=8,max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls,value):
        if not any(char.isupper() for char in value):
            raise ValueError("Password must contain an uppercase letter.")
        if not any(char.islower() for char in value):
            raise ValueError("Password must contain a lowercase letter.")
        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain a number.")
        return value


class UserResponse(BaseModel):
    id:UUID
    email:EmailStr
    full_name:str
    created_at:datetime
    status_flag:str

    model_config = ConfigDict(from_attributes=True)

class UserUpdateBySearch(BaseModel):
    search_email:EmailStr|None=None
    search_full_name:str|None=None

    full_name:str|None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )
    email:EmailStr|None = None

class UserDeactivateBySearch(BaseModel):
    search_email:EmailStr|None=None
    search_full_name:str|None= Field(
        default=None,
        min_length=2,
        max_length=200,
    )
    @model_validator(mode="after")
    def validate_search_criteria(self):
        if bool(self.search_email) == bool(self.search_full_name):
            raise ValueError("Please provide either search_email or search_full_name, but not both.")
        return self