# app/models/user.py
from sqlalchemy import Column, Integer, String, Boolean, Enum, TIMESTAMP
from sqlalchemy.sql import func
from app.config import Base
import enum


class RoleEnum(str, enum.Enum):
    admin    = "admin"
    agent    = "agent"
    customer = "customer"

    def __str__(self):
        return self.value   # ensures {{ user.role }} renders "admin" not "RoleEnum.admin"


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(100), nullable=False)
    email         = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role          = Column(Enum(RoleEnum), nullable=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(TIMESTAMP, server_default=func.now())
    updated_at    = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())