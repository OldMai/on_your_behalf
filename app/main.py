"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import config
from app.database import init_db
from app.services.llm_service import init_llm_service
from app.services.cartesia_service import init_cartesia_service
from app.api import intake, status, result


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    print("Starting Call Me Maybe backend server...")

    # Validate configuration
    try:
        config.validate()
        print("✓ Configuration validated")
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        print("Please set required environment variables in .env file")
        raise

    # Initialize database
    init_db(config.DATABASE_URL)
    print("✓ Database initialized")

    # Initialize services
    init_llm_service(config.ANTHROPIC_API_KEY)
    print("✓ LLM service initialized")

    init_cartesia_service(config.CARTESIA_API_KEY, config.CARTESIA_AGENT_ID)
    print("✓ Cartesia service initialized")

    print(f"Server ready on port {config.PORT}")

    yield

    # Shutdown
    print("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Call Me Maybe",
    description="Backend server for voice agent call orchestration",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(intake.router, tags=["Intake"])
app.include_router(status.router, tags=["Status"])
app.include_router(result.router, tags=["Results"])


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Call Me Maybe API",
        "version": "1.0.0",
        "description": "Backend server for voice agent call orchestration",
        "endpoints": {
            "POST /intake": "Submit a new call orchestration job",
            "GET /status/{job_id}": "Check the status of a job",
            "GET /result/{job_id}": "Get the final result of a completed job"
        },
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=config.PORT)
