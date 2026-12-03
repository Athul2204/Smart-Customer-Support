from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    # 🔥 Fix: limit bcrypt input size
    password = password[:72]
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # 🔥 Fix: same truncation during verification
    plain_password = plain_password[:72]
    return pwd_context.verify(plain_password, hashed_password)