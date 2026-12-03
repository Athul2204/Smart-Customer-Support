from fastapi import Request, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import get_db
from app.models.user import User, RoleEnum


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(status_code=401)

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        request.session.clear()
        raise HTTPException(status_code=401)

    return user


def require_role(role: RoleEnum):
    def checker(user: User = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(status_code=403)
        return user
    return checker