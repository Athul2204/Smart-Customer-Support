# app/models/ticket.py
from sqlalchemy import Column, Integer, String, ForeignKey, Enum, TIMESTAMP, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.config import Base
import enum


class TicketStatus(str, enum.Enum):
    open        = "open"
    in_progress = "in_progress"
    closed      = "closed"

    def __str__(self):
        return self.value   # ensures {{ ticket.status }} renders "open" not "TicketStatus.open"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=True)
    source = Column(String(50), default="manual")   # 'faq', 'rag', 'manual'

    status = Column(Enum(TicketStatus), default=TicketStatus.open)

    customer_id = Column(Integer, ForeignKey("users.id"))
    agent_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    replies = relationship(
        "TicketReply",
        back_populates="ticket",
        foreign_keys="TicketReply.ticket_id",
        cascade="all, delete-orphan"
    )


class TicketReply(Base):
    __tablename__ = "ticket_replies"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text, nullable=False)
    sender_role = Column(String(20))   # 'customer' | 'agent' | 'admin'
    created_at = Column(TIMESTAMP, server_default=func.now())

    ticket = relationship("Ticket", back_populates="replies",
                          foreign_keys=[ticket_id])
    user = relationship("User", foreign_keys=[user_id])