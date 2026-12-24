import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import auth
from app.config import settings
from app.database import engine

logger = logging.getLogger(__name__)

app = FastAPI(title="Dogovor API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)


@app.exception_handler(RequestValidationError)
def invalid_data(request, error):
    """Answer 422 without the input, because it can contain a password."""
    detail = [
        {
            "type": item["type"],
            "loc": item["loc"],
            # In the message for a wrong email, the text after ":" can repeat a part of it.
            "msg": item["msg"].partition(":")[0],
        }
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        # Leave out the error itself, because it can contain the database address.
        logger.error("Database check failed")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unavailable"})
    return {"status": "ok", "database": "ok"}
