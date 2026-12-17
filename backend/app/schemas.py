from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic_extra_types.phone_numbers import PhoneNumberValidator

from .models import Room_condition

PhoneNumberE164 = Annotated[
    str,
    PhoneNumberValidator(number_format="E164", default_region="RU"),
]


class TokenData(BaseModel):
    id: int
    role: Literal["user", "admin"]

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    phone: PhoneNumberE164 | None = Field(default=None, examples=["+79991234567"])
    password: str = Field(min_length=8)

class UserPasswordConfirm(BaseModel):
    current_password: str

class UserPasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)

class UserEmailUpdate(BaseModel):
    current_password: str
    new_email: EmailStr

class UserPhoneUpdate(BaseModel):
    current_password: str
    new_phone: PhoneNumberE164 | None = Field(examples=["+79991234567"])

class AdminRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class HotelAdminAssign(BaseModel):
    email: EmailStr

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: PhoneNumberE164 | None
    created_at: datetime


class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class RoomrentCreate(BaseModel):
    room_type_id: int
    from_date: date
    to_date: date


class RoomrentStatusUpdate(BaseModel):
    status: Literal["confirmed", "cancelled", "completed"]


class RoomBlockCreate(BaseModel):
    room_type_id: int
    from_date: date
    to_date: date
    reason: Room_condition
