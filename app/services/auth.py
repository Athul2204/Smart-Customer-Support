from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.models.user import User, RoleEnum
from app.schemas.user import UserCreate, UserLogin

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------------- REGISTER ----------------
def register_user(db: Session, user_data: UserCreate, role: RoleEnum):
    existing = db.query(User).filter(User.email == user_data.email).first()

    if existing:
        return None

    hashed_password = pwd_context.hash(user_data.password)

    user = User(
        name=user_data.name,
        email=user_data.email,
        password=hashed_password,
        role=role,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


# ---------------- LOGIN (SAFE) ----------------
def authenticate_user(db: Session, login_data: UserLogin):
    user = db.query(User).filter(User.email == login_data.email).first()

    # ✅ prevent crash if user not found
    if not user:
        return None, "User not found"

    # ✅ prevent crash if password missing
    if not user.password:
        return None, "Invalid password"

    # ✅ safe verify
    try:
        if not pwd_context.verify(login_data.password, user.password):
            return None, "Invalid password"
    except Exception:
        return None, "Password verification failed"

    return user, "success"