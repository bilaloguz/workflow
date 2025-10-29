"""
Main FastAPI application entry point.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
from datetime import datetime
import logging

from .routers import auth, users, workflows, fs, logs, triggers
from .routers.workflow_execution import router as workflow_execution_router
from .routers.workflow_monitoring import router as workflow_monitoring_router
from .core.config import settings


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Pamir Media Workflow Automation System...")
    
    # Start background tasks
    # TODO: Enable when scheduler is ready
    # asyncio.create_task(schedule_loop())
    
    yield
    
    # Shutdown
    logger.info("Shutting down Pamir Media Workflow Automation System...")


# Create FastAPI application
app = FastAPI(
    title="Pamir - Media Workflow Automation",
    description="A comprehensive media workflow automation system with context-based service communication",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Frontend dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
# TODO: Enable routers one by one to isolate startup issues
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workflows.router)
app.include_router(fs.router)
app.include_router(logs.router)
app.include_router(triggers.router)

# Include new workflow execution and monitoring routers
# TODO: Enable when startup issues are resolved
app.include_router(workflow_execution_router)
app.include_router(workflow_monitoring_router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to Pamir Media Workflow Automation System",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "system": "Pamir Media Workflow Automation"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


async def schedule_loop():
    """Background task for handling scheduled workflows"""
    while True:
        try:
            # Check for scheduled workflows that need to be executed
            # This is a placeholder for the actual scheduling logic
            logger.debug("Checking for scheduled workflows...")
            
            # Sleep for 1 minute before next check
            await asyncio.sleep(60)
            
        except Exception as e:
            logger.error(f"Error in schedule loop: {e}")
            await asyncio.sleep(60)  # Continue running even if there's an error


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=9876,
        reload=True,
        log_level="info"
    )


