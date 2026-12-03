# app/routers/landing.py
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import get_db
from app.models.faq import FAQ

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/home", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    faqs = db.query(FAQ).all()
    return templates.TemplateResponse("home.html", {
        "request": request,
        "faqs": faqs
    })
