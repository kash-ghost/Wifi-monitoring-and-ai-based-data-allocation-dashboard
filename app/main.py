"""
What this file does:
  1. Creates the FastAPI app with metadata
  2. Creates all database tables on startup
  3. Starts the background monitoring loop
  4. Mounts the two API routers (/users, /network)
  5. Serves the HTML dashboard at /dashboard
  6. Provides a health-check at /health
"""

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os

from app.config import settings
from app.database import engine, Base
from app.api import users, network
from app.monitor.loop import start_monitoring_loop
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "WiFi Monitoring System — Part 1 of the "
        "AI-Based Smart Bandwidth Allocation & "
        "WiFi Performance Optimization System"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.on_event("startup")
def on_startup():
    print("📦  Creating database tables (if they don't exist)...")
    Base.metadata.create_all(bind=engine)
    print("✅  Database ready.")

    # Start background monitoring thread
    start_monitoring_loop()

app.include_router(users.router)
app.include_router(network.router)

@app.get("/", tags=["Root"])
def root():
    return {
        "project":   settings.APP_NAME,
        "version":   settings.APP_VERSION,
        "endpoints": {
            "swagger_ui":   "/docs",
            "redoc":        "/redoc",
            "health":       "/health",
            "dashboard":    "/dashboard",
            "users_api":    "/users/",
            "network_api":  "/network/",
        },
    }

@app.get("/health", tags=["Health"])
def health():
    return {
        "status":    "healthy",
        "app":       settings.APP_NAME,
        "version":   settings.APP_VERSION,
        "simulator": settings.USE_SIMULATOR,
    }


DASHBOARD_DIR = os.path.join(os.path.dirname(__file__), "dashboard")
DASHBOARD_HTML = os.path.join(DASHBOARD_DIR, "index.html")


@app.get("/dashboard", tags=["Dashboard"], include_in_schema=False)
def dashboard():
    if os.path.exists(DASHBOARD_HTML):
        return FileResponse(DASHBOARD_HTML, media_type="text/html")
    return JSONResponse(
        status_code=404,
        content={"error": "Dashboard HTML not found."},
    )
