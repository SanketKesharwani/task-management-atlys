"""
PostgreSQL-specific database configuration.

This module provides PostgreSQL-specific database setup.
For environment-based database selection (PostgreSQL/SQLite), use core.db instead.

Usage:
    To use this PostgreSQL-only configuration, import from this module:
    from core.db_postgres import get_db, init_db, SessionLocal
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from typing import Generator
from core.config import settings
from models import Base


def create_postgres_engine():
    """
    Create PostgreSQL database engine with connection pooling.
    
    This function creates a PostgreSQL-specific engine with optimized settings
    for production use
    
    Returns:
        SQLAlchemy engine configured for PostgreSQL
        
    Raises:
        ValueError: If DATABASE_URL is not a PostgreSQL connection string
    """
    if not settings.DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
        raise ValueError(
            f"Invalid PostgreSQL DATABASE_URL: {settings.DATABASE_URL}. "
            "Expected format: postgresql://user:password@host:port/database"
        )
    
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
            "application_name": settings.PROJECT_NAME,
            "options": "-c timezone=utc"  # Set timezone to UTC
        }
    )


# Create PostgreSQL database engine
engine = create_postgres_engine()

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """
    Initialize database tables for PostgreSQL.
    
    Creates all tables defined in the models if they don't exist.
    """
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get PostgreSQL database session.
    
    Ensures proper session lifecycle management with automatic cleanup.
    
    Yields:
        Database session
        
    Example:
        ```python
        from core.db_postgres import get_db
        
        def some_function():
            db = next(get_db())
            # Use db session
        ```
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
