from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from typing import Generator
from core.config import settings
from models import Base


def create_engine_for_env():
    """
    Create database engine based on environment configuration.
    Uses PostgreSQL for production, SQLite for testing.
    
    Returns:
        SQLAlchemy engine
    """
    if settings.USE_POSTGRES:
        # PostgreSQL configuration
        return create_engine(
            settings.DATABASE_URL,
            poolclass=QueuePool,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_pre_ping=settings.DB_POOL_PRE_PING,
            echo=settings.DB_ECHO,
            # PostgreSQL-specific connection arguments
            connect_args={
                "connect_timeout": 10,
                "application_name": settings.PROJECT_NAME
            }
        )
    else:
        # SQLite configuration for testing
        return create_engine(
            settings.DATABASE_URL,
            poolclass=QueuePool,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_pre_ping=settings.DB_POOL_PRE_PING,
            echo=settings.DB_ECHO,
            # SQLite-specific connection arguments
            connect_args={"check_same_thread": False}
        )


# Create database engine based on environment
engine = create_engine_for_env()

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get database session.
    Ensures proper session lifecycle management.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

