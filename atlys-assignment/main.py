from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import settings
from core.db import init_db, SessionLocal
from core.init_data import init_default_roles_and_permissions, init_sample_tags
from api.v1.task_routes import router as task_router
from api.v1.auth_routes import router as auth_router
from api.v1.analytics_routes import router as analytics_router

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Task Management API with CRUD operations, bulk update, and JWT authentication"
)

# Configure CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For testing, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database tables and default data on application startup"""
    init_db()
    
    # Initialize default roles and permissions
    db = SessionLocal()
    try:
        init_default_roles_and_permissions(db)
        init_sample_tags(db)
    finally:
        db.close()

# Include API routers
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(task_router, prefix=settings.API_V1_PREFIX)
app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)

@app.get("/")
def read_root():
    """Root endpoint"""
    return {
        "message": "Atlys Task Management API",
        "version": settings.VERSION,
        "docs": "/docs"
    }