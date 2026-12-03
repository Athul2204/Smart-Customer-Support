# app/routers/ticket.py
from fastapi import APIRouter, Depends, Form, Request, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload
from typing import Optional

from app.config import get_db
from app.models.ticket import Ticket, TicketReply, TicketStatus
from app.models.user import User, RoleEnum

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_user(user_id: Optional[str], db: Session):
    try:
        uid = int(user_id) if user_id else None
    except (ValueError, TypeError):
        return None
    return db.query(User).filter(User.id == uid).first() if uid else None


# ── CREATE TICKET PAGE ─────────────────────────────────
@router.get("/tickets/create", response_class=HTMLResponse)
def create_ticket_page(
    request: Request,
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user or user.role != RoleEnum.customer:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse("ticket_create.html", {"request": request, "user": user})


# ── SUBMIT NEW TICKET ──────────────────────────────────
@router.post("/tickets/create")
def create_ticket(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form("other"),
    source: str = Form("manual"),
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user or user.role != RoleEnum.customer:
        return RedirectResponse("/login", status_code=303)

    ticket = Ticket(
        title=title,
        description=description,
        category=category,
        source=source,
        status=TicketStatus.open,
        customer_id=user.id,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return RedirectResponse(f"/tickets/{ticket.id}", status_code=303)


# ── LIST TICKETS ───────────────────────────────────────
@router.get("/tickets", response_class=HTMLResponse)
def view_tickets(
    request: Request,
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    if user.role == RoleEnum.customer:
        tickets = db.query(Ticket).filter(Ticket.customer_id == user.id).all()
    elif user.role == RoleEnum.agent:
        tickets = db.query(Ticket).filter(Ticket.agent_id == user.id).all()
    else:
        tickets = db.query(Ticket).all()

    enriched = []
    for t in tickets:
        cust = db.query(User).filter(User.id == t.customer_id).first()
        ag = db.query(User).filter(User.id == t.agent_id).first() if t.agent_id else None
        enriched.append({"ticket": t, "customer": cust, "agent": ag})

    return templates.TemplateResponse("tickets_list.html", {
        "request": request,
        "tickets": enriched,
        "user": user
    })


# ── VIEW SINGLE TICKET ─────────────────────────────────
@router.get("/tickets/{ticket_id}", response_class=HTMLResponse)
def view_ticket(
    ticket_id: int,
    request: Request,
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    ticket = db.query(Ticket).options(
        joinedload(Ticket.replies)
    ).filter(Ticket.id == ticket_id).first()

    if not ticket:
        return HTMLResponse("Ticket not found", status_code=404)

    replies_with_users = []
    for r in ticket.replies:
        sender = db.query(User).filter(User.id == r.user_id).first()
        replies_with_users.append({"reply": r, "sender": sender})

    agent = db.query(User).filter(User.id == ticket.agent_id).first() if ticket.agent_id else None
    customer = db.query(User).filter(User.id == ticket.customer_id).first()
    agents = db.query(User).filter(User.role == RoleEnum.agent, User.is_active == True).all()

    return templates.TemplateResponse("ticket_detail.html", {
        "request": request,
        "ticket": ticket,
        "user": user,
        "agent": agent,
        "customer": customer,
        "agents": agents,
        "replies": replies_with_users
    })


# ── ADD REPLY ──────────────────────────────────────────
@router.post("/tickets/{ticket_id}/reply")
def reply_ticket(
    ticket_id: int,
    message: str = Form(...),
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return RedirectResponse("/tickets", status_code=303)

    reply = TicketReply(
        ticket_id=ticket_id,
        user_id=user.id,
        message=message,
        sender_role=user.role.value
    )
    db.add(reply)

    if user.role in (RoleEnum.agent, RoleEnum.admin) and ticket.status == TicketStatus.open:
        ticket.status = TicketStatus.in_progress
        if not ticket.agent_id and user.role == RoleEnum.agent:
            ticket.agent_id = user.id

    db.commit()
    return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)


# ── ASSIGN AGENT ───────────────────────────────────────
@router.post("/tickets/{ticket_id}/assign")
def assign_agent(
    ticket_id: int,
    agent_id: int = Form(...),
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user or user.role != RoleEnum.admin:
        return RedirectResponse("/login", status_code=303)

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket:
        ticket.agent_id = agent_id if agent_id else None
        if agent_id and ticket.status == TicketStatus.open:
            ticket.status = TicketStatus.in_progress
        db.commit()
    return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)


# ── CLOSE TICKET ───────────────────────────────────────
@router.post("/tickets/{ticket_id}/close")
def close_ticket(
    ticket_id: int,
    user_id: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db)
):
    user = get_user(user_id, db)
    if not user or user.role == RoleEnum.customer:
        return RedirectResponse("/login", status_code=303)

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket:
        ticket.status = TicketStatus.closed
        db.commit()
    return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)