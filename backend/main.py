from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as user_router
from app.api.auth import router as auth_router
from app.core.config import settings
from app.api.resumes import router as resume_router
from app.api.resume_tailoring import router as tailoring_router

FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "react-app" / "dist"
FRONTEND_INDEX_FILE = FRONTEND_DIST_DIR / "index.html"

is_production = settings.environment.lower() == "production"

# Create the FastAPI application instance
app = FastAPI(title = settings.app_name,
              description = "An AI-powered resume generator that helps users create professional resumes effortlessly.",
              version = settings.app_version,
              debug=settings.debug and not is_production,
              docs_url="/docs" if not is_production else None,
              redoc_url="/redoc" if not is_production else None,
              openapi_url="/openapi.json" if not is_production else None)

# CORS configuration for local development and deployed frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_INDEX_FILE.is_file():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(FRONTEND_INDEX_FILE)

app.include_router(user_router)
app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(tailoring_router)

if FRONTEND_INDEX_FILE.is_file():
    _API_PREFIXES = ("auth/", "resumes/", "users/")
    _RESERVED_PATHS = {"auth", "resumes", "users", "health", "docs", "redoc", "openapi.json"}
    _DIST_ROOT = FRONTEND_DIST_DIR.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend_spa(full_path: str):
        if full_path in _RESERVED_PATHS or full_path.startswith(_API_PREFIXES):
            raise HTTPException(status_code=404, detail="Not Found")

        candidate = (_DIST_ROOT / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(_DIST_ROOT):
            return FileResponse(candidate)

        return FileResponse(FRONTEND_INDEX_FILE)