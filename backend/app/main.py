import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import engine
from app.mcp.tools import server as mcp_server
from app.routers import ask, auth, clients, notes, projects, requests, tags
from app.services.errors import Conflict, NotFound, TooManyAttempts, WrongLogin

# The services know nothing about HTTP, so their errors get a status code here.
SERVICE_ERROR_CODES = {WrongLogin: 401, NotFound: 404, Conflict: 409, TooManyAttempts: 429}

logger = logging.getLogger(__name__)

mcp_app = mcp_server.streamable_http_app(stateless_http=True, json_response=True)


@asynccontextmanager
async def lifespan(app):
    """Start and stop the MCP server together with the app."""
    async with mcp_server.session_manager.run():
        yield


app = FastAPI(title="Dogovor API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(clients.router)
app.include_router(projects.router)
app.include_router(requests.router)
app.include_router(notes.router)
app.include_router(tags.router)
app.include_router(ask.router)
# One route, because a mount at "/" would change how the API answers a wrong address or method.
app.add_route("/mcp", mcp_app)


@app.exception_handler(RequestValidationError)
def invalid_data(request, error):
    """Answer 422 without the input, because it can contain a password."""
    detail = [
        {
            "type": item["type"],
            # For an unknown field, the last part is its name, which is input too.
            "loc": item["loc"][:-1] if item["type"] == "extra_forbidden" else item["loc"],
            # In the message for a wrong email, the text after ":" can repeat a part of it.
            "msg": item["msg"].partition(":")[0],
        }
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


def service_error(request, error):
    code = SERVICE_ERROR_CODES[type(error)]
    return JSONResponse(status_code=code, content={"detail": str(error)})


for error_class in SERVICE_ERROR_CODES:
    app.add_exception_handler(error_class, service_error)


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
