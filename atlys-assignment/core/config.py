try:
    from pydantic_settings import BaseSettings
except ImportError:
    # Fallback for Pydantic v1
    from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    # Database settings
    # Use PostgreSQL for production, SQLite for testing
    USE_POSTGRES: bool = False  # Set to True to use PostgreSQL
    DATABASE_URL: str = "sqlite:///./atlys.db"
    # PostgreSQL connection string format:
    # postgresql://user:password@host:port/database
    # Example: postgresql://postgres:password@localhost:5432/atlys_db
    
    # API settings
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Atlys Task Management API"
    VERSION: str = "1.0.0"
    
    # Performance settings
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_PRE_PING: bool = True
    DB_ECHO: bool = False  # Set to True for SQL query logging
    
    # JWT Authentication settings
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = "atlys_secret_key"  # Secret key for HS256
    
    # Token expiration settings (in minutes)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15  # Short-lived access tokens
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # Longer-lived refresh tokens
    
    # Security settings
    BCRYPT_ROUNDS: int = 12  # Password hashing rounds
    PASSWORD_MIN_LENGTH: int = 8
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

