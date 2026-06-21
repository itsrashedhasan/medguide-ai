from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from dotenv import load_dotenv
from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Load .env from project root (one level above backend/)
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

raw_url = (os.getenv("POSTGRES_URL") or "").strip()
if not raw_url:
    raise RuntimeError("POSTGRES_URL is missing in .env")

# Force async driver prefix
url = raw_url
if url.startswith("postgresql://"):
    url = "postgresql+asyncpg://" + url[len("postgresql://"):]

parts = urlsplit(url)
q = dict(parse_qsl(parts.query, keep_blank_values=True))

# asyncpg does NOT accept sslmode in the URL; we use connect_args instead
q.pop("sslmode", None)

host = parts.hostname or ""
using_pooler = "pooler.supabase.com" in host

# If going through Supabase pooler, disable prepared stmt cache (PgBouncer-safe)
if using_pooler:
    q["prepared_statement_cache_size"] = "0"

clean_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), parts.fragment))

# asyncpg SSL requirement (instead of sslmode in URL)
connect_args: dict = {}
if host.endswith("supabase.com") or host.endswith("supabase.co"):
    connect_args["ssl"] = "require"

# ---------- SQLAlchemy setup ----------
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Chat(Base):
    __tablename__ = "chats"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ImageRec(Base):
    __tablename__ = "images"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    file_path: Mapped[str] = mapped_column(String(512))
    diagnosis: Mapped[str] = mapped_column(Text)
    details: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class VoiceRec(Base):
    __tablename__ = "voices"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    transcript: Mapped[str] = mapped_column(Text)
    audio_path: Mapped[str] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

engine = create_async_engine(
    clean_url,
    echo=False,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session

async def ensure_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
