from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.config import Base, engine

# models
from app.models import user, ticket

# routers
from app.routers import user as user_router
from app.routers import ticket as ticket_router
from app.routers import rag as rag_router
from app.routers import faq as faq_router
from app.routers import landing as landing_router

app = FastAPI(title="SmartDesk")

from starlette.middleware.sessions import SessionMiddleware

app.add_middleware(SessionMiddleware, secret_key="super-secret-key")

# ✅ SESSION (IMPORTANT)
app.add_middleware(
    SessionMiddleware,
    secret_key="super-secret-key-change-this"
)

# DB
Base.metadata.create_all(bind=engine)

# static
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# routers
app.include_router(landing_router.router)
app.include_router(user_router.router)
app.include_router(ticket_router.router)
app.include_router(rag_router.router)
app.include_router(faq_router.router)


# ✅ ROOT REDIRECT (FIXED)
@app.get("/")
def root(request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/home", status_code=303)

    # fallback
    return RedirectResponse("/dashboard/customer", status_code=303)