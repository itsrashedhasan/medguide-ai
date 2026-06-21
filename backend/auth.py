
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
import jwt
from pydantic import BaseModel, EmailStr
from pydantic_settings import BaseSettings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db, User

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

router = APIRouter(prefix="/api/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class Settings(BaseSettings):
    JWT_SECRET: str = "change-this"
    JWT_EXPIRES_HOURS: int = 1
    class Config:
        env_file = str(ROOT / ".env")
        extra = "ignore"
settings = Settings()

class SignupBody(BaseModel):
    email: EmailStr
    password: str

class LoginBody(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    token: str

async def create_token(user_id: int, email: str) -> str:
    exp = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRES_HOURS)
    payload = {"sub": str(user_id), "email": email, "exp": exp}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")

async def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

async def hash_password(pw: str) -> str:
    return pwd_context.hash(pw)

async def get_current_user(request: Request, creds: HTTPAuthorizationCredentials = Depends(security)):
    token = creds.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        request.state.user_id = payload.get("sub")
        request.state.email = payload.get("email")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.post("/signup", response_model=TokenOut)
async def signup(body: SignupBody, db: AsyncSession = Depends(get_db)):
    q = await db.execute(select(User).where(User.email == body.email))
    existing = q.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = await hash_password(body.password)
    user = User(email=body.email, password_hash=hashed)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    token = await create_token(user.id, user.email)
    return {"token": token}

@router.post("/login", response_model=TokenOut)
async def login(body: LoginBody, db: AsyncSession = Depends(get_db)):
    q = await db.execute(select(User).where(User.email == body.email))
    user = q.scalar_one_or_none()
    if not user or not await verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = await create_token(user.id, user.email)
    return {"token": token}

@router.get("/me")
async def me(payload=Depends(get_current_user)):
    return {"user_id": payload["sub"], "email": payload["email"]}
