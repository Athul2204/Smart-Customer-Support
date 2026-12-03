# app/schemas/user.py
from pydantic import BaseModel, EmailStr
from enum import Enum


class RoleEnum(str, Enum):
    customer = "customer"
    agent    = "agent"
    admin    = "admin"


class UserCreate(BaseModel):
    name:     str
    email:    EmailStr
    password: str


class UserLogin(BaseModel):
    email:    EmailStr
    password: str


class UserResponse(BaseModel):
    id:    int
    name:  str
    email: EmailStr
    role:  RoleEnum

    class Config:
        from_attributes = True