# backend/app.py
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse  # <-- add this
from fastapi.staticfiles import StaticFiles
from pydantic_settings import BaseSettings

# 1) Load .env FIRST
ROOT = Path(__file__).resolve().parents[1]  # points to: <project>/src
load_dotenv(ROOT / ".env")

# 2) THEN import modules that might read env vars
from .db import ensure_tables
from .auth import router as auth_router
from .chatbot_agent import router as chat_router
from .image_agent import router as image_router
from .voice_agent import router as voice_router


class Settings(BaseSettings):
    ALLOWED_ORIGINS: str = "http://localhost:5500,http://127.0.0.1:5500"
    class Config:
        env_file = str(ROOT / ".env")
        extra = "ignore"

settings = Settings()

app = FastAPI(title="Multimodal Medical Chatbot", version="0.1.0")

origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
static_dir = Path(__file__).parent / "static"
(static_dir / "uploads").mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir), html=True), name="static")

# Redirect the root (/) to the landing page
@app.get("/")
async def landing():
    return RedirectResponse(url="/static/index.html")

# API routers
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(image_router)
app.include_router(voice_router)

@app.on_event("startup")
async def on_startup():
    await ensure_tables()

@app.get("/api/health")
async def health():
    return {"status": "ok"}