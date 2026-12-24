from config import settings
from logging_config import request_id_context, setup_logging

setup_logging(level=settings.log_level)

import logging
from uuid import uuid4
logger = logging.getLogger(__name__)
from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from dependencies import get_current_user
from models import User, UserIn
from sqlmodel import Session, select
from typing import Annotated
from database import get_session
from routers import users, auth, bookings, pets, services, businesses, health
from security import get_password_hash

from fastapi.middleware.cors import CORSMiddleware
import time

sessiondp= Annotated[Session, Depends(get_session)]

app = FastAPI(title="Petino", debug=settings.debug)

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

#adding exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "-")
    logger.exception(
        "Unhandled error: %s %s",
        request.method,
        request.url.path,
        extra={"request_id": request_id},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers={"X-Request-ID": request_id},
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
    logger.info("→ %s %s", request.method, request.url.path)
    response = await call_next(request)
    logger.info(
        "← %s %s [%s]",
        request.method,
        request.url.path,
        response.status_code,
    )
    return response


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid4())
    request.state.request_id = request_id
    token = request_id_context.set(request_id)

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_context.reset(token)

#including routers
app.include_router(auth.router)
app.include_router(bookings.router)
app.include_router(pets.router)
app.include_router(services.router)
app.include_router(businesses.router)
app.include_router(users.router)
app.include_router(health.router)

@app.get("/")
def root():
    return {"message": "Welcome to the Petio"}

