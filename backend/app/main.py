
import logging
import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException 
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.models.db import User
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.db import UserRole
from app.schemas._init_ import PatientCreate, PatientUpdate, PatientResponse
from app.services.auth import get_current_user
from app.services.auth_services import require_roles
from app.services import patient_service
from app.utils.exceptions import (
    
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from app.routers import auth, reports, websockets,doctor,patient,appointment
from config import settings


# ─── FIX: Force UTF-8 for Windows ─────────────────────────────────────────────
sys.stdout.reconfigure(encoding='utf-8')

# ─── Logging (FIXED) ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),                      # console (UTF-8)
        logging.FileHandler("hospital.log", encoding="utf-8")   # file (UTF-8)
    ]
)
logger = logging.getLogger(__name__)

# ─── Rate Limiter ─────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == "admin").first():
            admin = User(
                username="admin",
                email="admin@hospital.com",
                hashed_password=("admin123"),
                role="admin"
            )
            db.add(admin)
            db.commit()
            logger.info("Default admin created: admin / admin123")
    finally:
        db.close()
    logger.info("Hospital Management System started ✅")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Hospital Management System",
    version="2.0.0",
    lifespan=lifespan
)

# ─── Rate Limiter ─────────────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ─── Global Exception Handlers ────────────────────────────────────────────────
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request Logging (SAFE) ───────────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request, call_next):
    try:
        logger.info(f"→ {request.method} {request.url.path}")
        response = await call_next(request)
        logger.info(f"← {request.method} {request.url.path} [{response.status_code}]")
        return response
    except Exception as e:
        logger.error(f"Logging failed: {e}")
        raise

# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(doctor.router)
app.include_router(patient.router)
app.include_router(appointment.router)
app.include_router(reports.router)
app.include_router(websockets.router)

@app.get("/", tags=["Health"])
def root():
    return {"success": True, "message": "Hospital Management System API v2.0", "docs": "/docs"}

@app.get("/health", tags=["Health"])
def health():
    return {"success": True, "message": "healthy", "version": "2.0.0"}

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)    
