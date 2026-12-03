# app/config.py
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import OperationalError

# ---------------------------------------------------------------------------
# Read credentials from environment variables (set them in a .env file or
# export before running).  The defaults below match a typical local dev setup.
# ---------------------------------------------------------------------------
DB_USER     = os.getenv("DB_USER",     "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")
DB_HOST     = os.getenv("DB_HOST",     "localhost")
DB_PORT     = os.getenv("DB_PORT",     "3306")
DB_NAME     = os.getenv("DB_NAME",     "smartdesk")

DATABASE_URL = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    "?charset=utf8mb4"
)

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,    # drops & reconnects stale connections automatically
    pool_recycle=3600,     # recycle connections every hour
    connect_args={
        "charset": "utf8mb4",
        "connect_timeout": 10,
    },
)

# Verify DB connection at startup and give a clear error message
try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
except OperationalError as e:
    import sys
    print(
        "\n[ERROR] Cannot connect to the database!\n"
        f"  URL: mysql+pymysql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}\n"
        f"  Reason: {e.orig}\n\n"
        "  Fix checklist:\n"
        "    1. Is MySQL/MariaDB running?  (systemctl start mysql)\n"
        "    2. Does the database exist?   (CREATE DATABASE smartdesk;)\n"
        "    3. Are DB_USER / DB_PASSWORD / DB_HOST env vars correct?\n",
        file=sys.stderr,
    )
    sys.exit(1)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    except OperationalError as e:
        db.rollback()
        raise RuntimeError(f"Database error: {e}") from e
    finally:
        db.close()