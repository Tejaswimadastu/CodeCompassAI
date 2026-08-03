import os
import sys

# Add the workspace root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.config import settings
from app.utils.logger import logger
from app.api.auth import router as auth_router
from app.api.repos import router as repos_router
from app.api.chats import router as chats_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Intelligent repository parsing and code understanding assistant.",
    version="1.0.0",
)

# CORS Configuration
origins = [
    f"http://localhost:{settings.FRONTEND_PORT}",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "*"  # Fallback for dynamic development routing
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for local API sandbox
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(repos_router, prefix="/api/v1")
app.include_router(chats_router, prefix="/api/v1")

@app.on_event("startup")
def startup_event():
    logger.info("========================================")
    logger.info(f"Starting {settings.PROJECT_NAME} in environment: {settings.ENV}")
    logger.info(f"Database URL configured: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")
    logger.info("========================================")

@app.get("/")
def read_root():
    return {"message": "Hello CodeCompass"}

# Fallback for debugging local file execution
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.BACKEND_PORT, reload=True)
