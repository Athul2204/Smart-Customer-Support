from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import get_db
from app.schemas.user import UserCreate, UserLogin
from app.services.auth import register_user, authenticate_user
from app.models.user import RoleEnum, User
from app.dependencies.auth import require_role

from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# =========================
# LOGIN
# =========================
@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        user, message = authenticate_user(
            db, UserLogin(email=email, password=password)
        )

        if not user:
            return templates.TemplateResponse("login.html", {
                "request": request,
                "error": message
            })

        # ✅ Store session
        request.session["user_id"] = user.id

        # ✅ Role-based redirect
        if user.role == RoleEnum.admin:
            return RedirectResponse("/dashboard/admin", status_code=303)

        if user.role == RoleEnum.agent:
            return RedirectResponse("/dashboard/agent", status_code=303)

        return RedirectResponse("/dashboard/customer", status_code=303)

    except Exception as e:
        print("LOGIN ERROR:", e)
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Server error"
        })


# =========================
# LOGOUT
# =========================
@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# =========================
# REGISTER (CUSTOMER)
# =========================
@router.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@router.post("/register")
def register(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db,
            UserCreate(name=name, email=email, password=password),
            RoleEnum.customer
        )

        if not user:
            return templates.TemplateResponse("register.html", {
                "request": request,
                "error": "Email already exists"
            })

        return RedirectResponse("/login?registered=1", status_code=303)

    except Exception as e:
        print("REGISTER ERROR:", e)
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Server error"
        })


# =========================
# ADMIN SETUP (ONLY ONCE)
# =========================
@router.get("/setup/admin")
def setup_admin_page(request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.role == RoleEnum.admin).first()

    if existing:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse("setup_admin.html", {
        "request": request
    })


@router.post("/setup/admin")
def create_admin(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        existing = db.query(User).filter(User.role == RoleEnum.admin).first()

        if existing:
            return RedirectResponse("/login", status_code=303)

        register_user(
            db,
            UserCreate(name=name, email=email, password=password),
            RoleEnum.admin
        )

        return RedirectResponse("/login?setup=success", status_code=303)

    except Exception as e:
        print("ADMIN CREATE ERROR:", e)
        return templates.TemplateResponse("setup_admin.html", {
            "request": request,
            "error": "Server error"
        })


# =========================
# DASHBOARDS
# =========================
@router.get("/dashboard/admin")
def admin_dashboard(
    request: Request,
    user=Depends(require_role(RoleEnum.admin)),
):
    return templates.TemplateResponse("dashboard_admin.html", {
        "request": request,
        "user": user
    })


@router.get("/dashboard/agent")
def agent_dashboard(
    request: Request,
    user=Depends(require_role(RoleEnum.agent)),
):
    return templates.TemplateResponse("dashboard_agent.html", {
        "request": request,
        "user": user
    })


@router.get("/dashboard/customer")
def customer_dashboard(
    request: Request,
    user=Depends(require_role(RoleEnum.customer)),
):
    return templates.TemplateResponse("dashboard_customer.html", {
        "request": request,
        "user": user
    })


# =========================
# ADMIN → ADD AGENT
# =========================
@router.post("/admin/add-agent")
def add_agent(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
    user=Depends(require_role(RoleEnum.admin)),
):
    try:
        register_user(
            db,
            UserCreate(name=name, email=email, password=password),
            RoleEnum.agent
        )

        return RedirectResponse("/dashboard/admin#agents", status_code=303)

    except Exception as e:
        print("ADD AGENT ERROR:", e)
        return RedirectResponse("/dashboard/admin", status_code=303)