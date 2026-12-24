import logging
from fastapi import APIRouter
from sqlalchemy.exc import SQLAlchemyError
from fastapi.responses import JSONResponse
from database import engine
from sqlalchemy import text

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])

@router.get("/database")
def health_check():
    api_status = "ok"
    db_status = "ok"

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # خطای اصلی فقط در سمت سرور لاگ می‌شود
        logger.exception("Database health check failed")
        db_status = "unavailable"
        return JSONResponse(
            status_code=503,
            content={
                "api": api_status,
                "database": db_status,
            },
        )

    return JSONResponse(
                status_code=200,
                content={
                    "api": api_status,
                    "database": db_status,
                })