from .logging_config import setup_logging
setup_logging(level="INFO") # always should be before any other code 
import logging
logger = logging.getLogger(__name__)
from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from .dependencies import get_current_user
from .models import User, UserIn
from sqlmodel import Session, select
from typing import Annotated
from .database import get_session, create_db_and_tables
from .routers import users, auth, bookings, pets, services, businesses
from .security import get_password_hash
from contextlib import asynccontextmanager

from fastapi.middleware.cors import CORSMiddleware
import time

sessiondp= Annotated[Session, Depends(get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app= FastAPI(title="Petino", lifespan=lifespan)

#adding exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error: {request.method} {request.url.path}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},   # ← پیام عمومی
    )

#adding middlewares
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    return response

@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"→ {request.method} {request.url.path}")
    try:
        response = await call_next(request)
        logger.info(f"← {request.method} {request.url.path} [{response.status_code}]")
        return response
    except Exception:
        logger.exception(f"✗ {request.method} {request.url.path}")
        raise

origins = [
    "http://localhost:8000",          # production
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#including routers
app.include_router(auth.router)
app.include_router(bookings.router)
app.include_router(pets.router)
app.include_router(services.router)
app.include_router(businesses.router)
app.include_router(users.router)

@app.get("/")
def root():
    return {"message": "Welcome to the Petio"}

