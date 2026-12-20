"""FastAPI application entrypoint and static PWA hosting."""

from contextlib import asynccontextmanager
import logging
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from api.auth import router as auth_router
from api.interview import router as interview_router
from api.routes import router as api_router
from api.sessions import router as sessions_router
from core.config import settings
from core.db import init_db
from core.limiter import limiter


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Semmal AI Copilot API",
    description="Backend API for Semmal Multi-Agent Career & Hiring Copilot",
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1/sessions")
app.include_router(interview_router, prefix="/api/v1")

try:
    from google.genai.errors import APIError

    @app.exception_handler(APIError)
    async def genai_api_error_handler(request: Request, exc: APIError):
        logging.error("GenAI API Error: %s", exc.message)
        status_code = exc.code if hasattr(exc, "code") and exc.code else 503
        if status_code < 400 or status_code > 599:
            status_code = 503
        return JSONResponse(
            status_code=status_code,
            content={
                "detail": "AI service is currently unavailable or rate limited. Please wait a moment and try again."
            },
        )
except ImportError:
    pass


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "semmal"}


@app.get("/api/v1/metrics")
def llm_telemetry_metrics():
    from core.llm_client import get_llm_metrics

    return get_llm_metrics()


if os.path.exists("static"):
    app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
