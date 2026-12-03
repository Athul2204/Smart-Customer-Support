# app/models/faq.py
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from app.config import Base


class FAQ(Base):
    __tablename__ = "faqs"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(String(400), nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String(100), nullable=True)   # power, display, network, etc.
    created_at = Column(TIMESTAMP, server_default=func.now())
